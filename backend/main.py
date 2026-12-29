
import json
import io
import os
import re
import time
import zipfile
import urllib.request
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sarvamai import SarvamAI


# ==========================================
# 1. CONFIGURATION
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

API_KEY = os.getenv("SARVAM_API_KEY")
print("SARVAM API KEY LOADED:", bool(API_KEY))

app = FastAPI(title="LabelLens API")


# ==========================================
# 2. CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "https://thelabellens.vercel.app",
    ],
    allow_origin_regex=(
        r"https://thelabellens-[a-z0-9-]+-"
        r"rishabhburnwal090-2536s-projects\.vercel\.app"
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# 3. NUTRITION CALCULATIONS
# ==========================================

NUTRIENT_KEYS = {
    "energy_kcal": [r"^energy(?:\s*\(kcal\))?$"],
    "protein_g": [r"^protein(?:\s+content)?(?:\s*\(g\))?$"],
    "carbohydrates_g": [r"^total\s+carbohydrate(?:s)?(?:\s*\(g\))?$",
                        r"^carbohydrate(?:s)?(?:\s*\(g\))?$"],
    "total_fat_g": [r"^(?:total\s+)?fat(?:\s+content)?(?:\s*\(g\))?$"],
    "saturated_fat_g": [r"^saturated\s+fat(?:\s*\(g\))?$"],
    "sugar_g": [r"^(?:total\s+)?sugar(?:s)?(?:\s*\(g\))?$"],
    "added_sugar_g": [r"^added\s+sugars?(?:\s*\(g\))?$"],
    "dietary_fiber_g": [r"^dietary\s+fib(?:re|er)(?:\s*\(g\))?$"],
    "sodium_mg": [r"^sodium(?:\s*\(mg\))?$"],
}

def scale_nutrition(nutrition, factor):
    """Scale verified per-100g values."""

    return {
        key: (
            round(value * factor, 2)
            if isinstance(value, (int, float))
            and not isinstance(value, bool)
            else None
        )
        for key, value in nutrition.items()
    }


def clean_json_response(raw_text):
    """Remove accidental Markdown fences."""

    cleaned = raw_text.strip()

    if cleaned.startswith("```"):
        cleaned = re.sub(
            r"^```(?:json)?\s*",
            "",
            cleaned,
            flags=re.IGNORECASE
        )
        cleaned = re.sub(r"\s*```$", "", cleaned)

    return cleaned.strip()


# ==========================================
# 4. DETERMINISTIC NUTRITION EXTRACTION
# ==========================================

def parse_nutrition_table(table_text):
    """Extract nutrition values from HTML or plain-text OCR tables.

    The first numeric value after a nutrient label is treated as the
    declared value. If the table header declares a per-X-g basis, values
    are converted to per 100 g for consistent downstream calculations.
    """
    nutrition = {key: None for key in NUTRIENT_KEYS}
    if not table_text:
        return nutrition

    text = table_text.replace("\xa0", " ")

    # Extract a declared nutrition basis, such as "per 30 g" or "per 100g".
    basis_match = re.search(
        r"\bper\s*(\d+(?:\.\d+)?)\s*g\b",
        re.sub(r"<[^>]+>", " ", text),
        flags=re.IGNORECASE,
    )
    basis_grams = float(basis_match.group(1)) if basis_match else 100.0
    factor = 100.0 / basis_grams if basis_grams > 0 else 1.0

    def assign_value(label_text, value_text):
        label = re.sub(r"<[^>]+>", " ", label_text)
        label = re.sub(r"\s+", " ", label).strip().lower()
        value_text = value_text.replace(",", "").strip()
        # OCR table cells often include units (e.g. "602 kcal", "12.95 g",
        # "788 mg"). Accept a single numeric value with an optional unit.
        # Keep inequalities such as "<0.1 g" unparsed rather than inventing
        # an exact value for them.
        numeric_match = re.fullmatch(
            r"(-?\d+(?:\.\d+)?)\s*(?:kcal|g|mg)?",
            value_text,
            flags=re.IGNORECASE,
        )
        if not numeric_match:
            return
        value = float(numeric_match.group(1))
        for key, patterns in NUTRIENT_KEYS.items():
            if any(re.fullmatch(pattern, label, flags=re.IGNORECASE)
                   for pattern in patterns):
                nutrition[key] = round(value * factor, 2)
                return

    # First try HTML table rows, retaining cell boundaries.
    rows = re.findall(
        r"<tr\b[^>]*>(.*?)</tr>", text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    for row in rows:
        cells = re.findall(
            r"<t[dh]\b[^>]*>(.*?)</t[dh]>", row,
            flags=re.IGNORECASE | re.DOTALL,
        )
        cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip()
                 for c in cells]
        if len(cells) >= 2:
            assign_value(cells[0], cells[1])

    # OCR structured blocks are often plain text rather than HTML.
    # Parse lines like "Protein content (g) 1.3 2.6".
    plain = re.sub(r"<[^>]+>", "\n", text)
    for raw_line in plain.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip(" |\t")
        if not line:
            continue
        # Split at the first numeric token; the preceding text is the
        # nutrient label and the first number is its declared value.
        line_match = re.match(
            r"^(.*?)\s*(?:[:|]\s*)?(-?\d+(?:\.\d+)?)(?:\s|$|\|)",
            line,
        )
        if line_match:
            label_text = line_match.group(1).strip(" :|\t")
            value_text = line_match.group(2)
            assign_value(label_text, value_text)

    return nutrition


def get_declared_weight(text, label):
    """Extract declared serving or pack weight from OCR text."""

    # OCR may contain HTML table markup. Remove tags and normalise
    # whitespace so patterns can match across table-cell boundaries.
    clean_text = re.sub(r"<[^>]+>", " ", text or "")
    clean_text = re.sub(r"\s+", " ", clean_text)

    patterns = {
        "pack": [
            r"(?:Net\s*(?:Weight|Quantity)|Pack\s*Size)"
            r"\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*(kg|g)\b",
            r"BROWN\s+BREAD\s+(\d+(?:\.\d+)?)\s*(kg|g)\b",
        ],
        "serving": [
            # Examples: "Serving Size 30g", "Serving size is 20g",
            # and OCR footnotes such as "Per Serve size is 20g".
            r"(?:Per\s+)?(?:Serving\s*Size|Serve\s*Size|Serving|Serve)"
            r"\s*(?:is|of|:)?\s*\(?\s*(\d+(?:\.\d+)?)\s*(kg|g)\s*\)?",
            r"(\d+(?:\.\d+)?)\s*(kg|g)\s*(?:per\s+)?(?:serving|serve)\b",
            r"RDA\s*%?\s*/\s*"
            r"(\d+(?:\.\d+)?)\s*(kg|g)\s*Per\s+(?:Serving|Serve)\b",
            r"RDA\s*%?\s*/\s*"
            r"(\d+(?:\.\d+)?)\s*(kg|g)\b",
        ],
    }

    if label not in patterns:
        return None

    for pattern in patterns[label]:
        match = re.search(pattern, clean_text, flags=re.IGNORECASE)
        if match:
            value = float(match.group(1))
            unit = match.group(2).lower()
            if unit == "kg":
                value *= 1000
            return value

    return None


# ==========================================
# 5. STRUCTURED OCR EXTRACTION
# ==========================================

def get_structured_ocr(client, job_id):

    results = client.doc_ai.get_results(
        job_id=job_id
    )

    all_blocks = []
    table_blocks = []

    for document in results.documents:

        for page in document.pages:

            sorted_blocks = sorted(
                page.blocks,
                key=lambda block: (
                    block.reading_order
                    if block.reading_order is not None
                    else 0
                )
            )

            for block in sorted_blocks:

                block_text = (block.text or "").strip()

                if not block_text:
                    continue

                layout = str(
                    block.layout_tag or ""
                ).lower()

                entry = {
                    "page": page.page_num,
                    "layout": layout,
                    "text": block_text
                }

                all_blocks.append(entry)

                if "table" in layout:
                    table_blocks.append(entry)

    return all_blocks, table_blocks


def build_analysis_text(markdown_text, blocks, table_blocks):

    parts = [
        "===== ORIGINAL MARKDOWN OCR =====",
        markdown_text,
        "\n===== STRUCTURED OCR BLOCKS ====="
    ]

    for block in blocks:

        parts.append(
            f"[Page {block['page']} | {block['layout']}]\n"
            f"{block['text']}"
        )

    if table_blocks:

        parts.append("\n===== DETECTED TABLE BLOCKS =====")

        for table in table_blocks:

            parts.append(
                f"[Page {table['page']}]\n"
                f"{table['text']}"
            )

    return "\n\n".join(parts)


# ==========================================
# 6. HOME / HEALTH CHECK
# ==========================================

@app.get("/")
def home():

    return {
        "message": "LabelLens API is running!"
    }


# ==========================================
# 7. FOOD LABEL ANALYSIS
# ==========================================

@app.post("/analyze")
def analyze_label(file: UploadFile = File(...)):

    if not API_KEY:

        raise HTTPException(
            status_code=500,
            detail="Sarvam API key is not configured."
        )

    allowed_types = [
        "image/jpeg",
        "image/png"
    ]

    if file.content_type not in allowed_types:

        raise HTTPException(
            status_code=400,
            detail="Please upload a JPG or PNG image."
        )

    try:

        # ==================================
        # STEP 1: READ IMAGE
        # ==================================

        image_bytes = file.file.read()

        if not image_bytes:

            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty."
            )

        print("\n========== NEW LABEL SCAN ==========")
        print("FILE:", file.filename)
        print("IMAGE SIZE:", len(image_bytes), "bytes")

        # ==================================
        # STEP 2: INITIALISE SARVAM
        # ==================================

        client = SarvamAI(
            api_subscription_key=API_KEY
        )

        # ==================================
        # STEP 3: DOCUMENT OCR
        # ==================================

        job = client.doc_ai.parse(
            file=[
                (
                    file.filename or "food-label.jpg",
                    io.BytesIO(image_bytes),
                    file.content_type,
                )
            ],
            language="en-IN",
            output_format="md",
        )

        print("OCR JOB CREATED:", job.job_id)

        # ==================================
        # STEP 4: WAIT FOR OCR
        # ==================================

        terminal_statuses = {
            "completed",
            "partially_completed",
            "failed",
            "rejected",
        }

        status = None

        for attempt in range(30):

            status = client.doc_ai.get_status(
                job_id=job.job_id
            )

            print(
                f"OCR STATUS CHECK {attempt + 1}:",
                status.status
            )

            if status.status in terminal_statuses:
                break

            time.sleep(2)

        if status is None or status.status not in {
            "completed",
            "partially_completed",
        }:

            raise HTTPException(
                status_code=502,
                detail="Could not extract text from the image."
            )

        # ==================================
        # STEP 5: DOWNLOAD OCR RESULT
        # ==================================

        download = client.doc_ai.get_download_url(
            job_id=job.job_id
        )

        with urllib.request.urlopen(
            download.url,
            timeout=30
        ) as response:

            zip_bytes = response.read()

        # ==================================
        # STEP 6: READ MARKDOWN
        # ==================================

        with zipfile.ZipFile(
            io.BytesIO(zip_bytes)
        ) as archive:

            markdown_files = sorted(
                name
                for name in archive.namelist()
                if name.lower().endswith(".md")
            )

            if not markdown_files:

                raise HTTPException(
                    status_code=502,
                    detail="No Markdown output was found."
                )

            extracted_text = "\n\n".join(
                archive.read(name).decode("utf-8")
                for name in markdown_files
            )

        if not extracted_text.strip():

            raise HTTPException(
                status_code=422,
                detail="No readable label text was found."
            )

        print("\n========== MARKDOWN OCR OUTPUT ==========")
        print(extracted_text)

        # ==================================
        # STEP 7: STRUCTURED OCR
        # ==================================

        all_blocks, table_blocks = get_structured_ocr(
            client,
            job.job_id
        )

        print("\n========== DETECTED TABLE BLOCKS ==========")

        for table in table_blocks:
            print(table["text"])

        print("===========================================\n")

        # ==================================
        # STEP 8: BUILD ANALYSIS INPUT
        # ==================================

        analysis_input = build_analysis_text(
            extracted_text,
            all_blocks,
            table_blocks
        )

        # ==================================
        # STEP 9: EXTRACT NUTRITION DIRECTLY
        # ==================================

        nutrition_source = "\n".join(
            [extracted_text] + [table["text"] for table in table_blocks]
        )

        nutrition = parse_nutrition_table(
            nutrition_source
        )

        print("\n========== PARSED NUTRITION ==========")
        print(nutrition)
        print("======================================\n")

        # ==================================
        # STEP 10: EXTRACT WEIGHTS
        # ==================================

        # Search both Markdown and structured OCR. The serving basis
        # can appear in a structured table block rather than Markdown.
        weight_source = analysis_input

        pack_size = get_declared_weight(
            weight_source,
            "pack"
        )

        serving_size = get_declared_weight(
            weight_source,
            "serving"
        )

        # Some labels state the number of servings rather than net weight.
        # Derive pack size only when both serving size and serving count
        # are explicitly present in the OCR text.
        if pack_size is None and serving_size is not None:
            servings_match = re.search(
                r"\b(\d+)\s*servings?\s+in\s+this\s+pack\b",
                weight_source,
                flags=re.IGNORECASE,
            )
            if servings_match:
                pack_size = int(servings_match.group(1)) * serving_size

        print("PARSED SERVING SIZE:", serving_size)
        print("PARSED PACK SIZE:", pack_size)
        print("NUTRITION SOURCE LENGTH:", len(nutrition_source))

        # ==================================
        # STEP 11: SARVAM AI ANALYSIS
        # ==================================

        ai_response = client.chat.completions_v2(
            model="sarvam-105b-conversations",
            messages=[
                {
                    "role": "system",
                    "content": """
You are LabelLens, a food label intelligence assistant.

Analyse ONLY the supplied extracted food label.

Return ONLY one valid JSON object.

Use exactly this structure:

{
  "product_name": null,
  "ingredients": [],
  "allergens": [],
  "marketing_claims": [],
  "fitness_insight": "",
  "key_observations": []
}

Rules:

1. Use only information present in the OCR.
2. Do not invent product details.
3. Ingredients must come from the label.
4. Allergens must be explicitly declared.
5. Marketing claims must reflect actual label claims.
6. Key observations must be evidence-based.
7. Fitness insight must be concise and balanced.
8. Do not make medical diagnoses or safety guarantees.
9. Do not invent nutritional values.
10. Do not infer missing serving sizes.
"""
                },
                {
                    "role": "user",
                    "content": (
                        "Analyse this food label:\n\n"
                        + analysis_input
                    )
                }
            ],
        )

        # ==================================
        # STEP 12: READ AI RESPONSE
        # ==================================

        raw_analysis = (
            ai_response.choices[0].message.content
        )

        if not raw_analysis:

            raise HTTPException(
                status_code=502,
                detail="Sarvam returned an empty analysis."
            )

        print("\n========== SARVAM ANALYSIS ==========")
        print(raw_analysis)
        print("=====================================\n")

        # ==================================
        # STEP 13: PARSE JSON
        # ==================================

        try:

            structured_analysis = json.loads(
                clean_json_response(raw_analysis)
            )

        except json.JSONDecodeError:

            raise HTTPException(
                status_code=502,
                detail="Sarvam returned invalid JSON."
            )

        if not isinstance(structured_analysis, dict):

            raise HTTPException(
                status_code=502,
                detail="Invalid analysis format."
            )

        required_fields = [
            "product_name",
            "ingredients",
            "allergens",
            "marketing_claims",
            "fitness_insight",
            "key_observations",
        ]

        if not all(
            field in structured_analysis
            for field in required_fields
        ):

            raise HTTPException(
                status_code=502,
                detail="The AI response is missing required fields."
            )

        # ==================================
        # STEP 14: BUILD FINAL ANALYSIS
        # ==================================

        structured_analysis["nutrition"] = nutrition
        structured_analysis["serving_size_g"] = serving_size
        structured_analysis["pack_size_g"] = pack_size

        # ==================================
        # STEP 15: GENERATE NUTRITION OPTIONS
        # ==================================

        available_options = [
            {
                "id": "per_100g",
                "label": "Per 100 g",
                "weight_g": 100,
                "basis": "label"
            }
        ]

        nutrition_per_serving = None
        nutrition_per_pack = None

        if serving_size is not None:

            nutrition_per_serving = scale_nutrition(
                nutrition,
                serving_size / 100
            )

            available_options.append({
                "id": "per_serving",
                "label": f"Per serving ({serving_size:g} g)",
                "weight_g": serving_size,
                "basis": "calculated"
            })

        if pack_size is not None:

            nutrition_per_pack = scale_nutrition(
                nutrition,
                pack_size / 100
            )

            available_options.append({
                "id": "per_pack",
                "label": f"Per pack ({pack_size:g} g)",
                "weight_g": pack_size,
                "basis": "calculated"
            })

        # ==================================
        # STEP 16: FINAL RESPONSE
        # ==================================

        print("\n========== FINAL NUTRITION ==========")
        print(nutrition)
        print("====================================\n")

        return {
            "success": True,
            "filename": file.filename,
            "extracted_text": extracted_text,
            "analysis": structured_analysis,

            "nutrition_options": {
                "available": available_options,
                "per_100g": nutrition,
                "per_serving": nutrition_per_serving,
                "per_pack": nutrition_per_pack
            }
        }

    except HTTPException:
        raise

    except Exception as error:

        print("Label analysis error:", repr(error))

        raise HTTPException(
            status_code=500,
            detail="Something went wrong while analysing the label."
        )
