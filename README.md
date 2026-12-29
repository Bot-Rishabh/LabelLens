# LabelLens – Look Beyond the Label

**An AI-powered food label intelligence assistant that helps people understand what they're really eating.**

🌐 **Live Demo:** https://thelabellens.vercel.app

📦 **GitHub Repository:** https://github.com/Bot-Rishabh/LabelLens

---

LabelLens makes packaged food labels easier to understand. By combining document intelligence and large language models, it extracts nutritional information and explains ingredients, allergens, and product claims in a simple, accessible way.

## The Problem

Food packaging contains important information, but understanding it isn't always easy.

- Ingredient lists can be confusing.
- Nutritional information is presented in different formats.
- Marketing claims can make products appear healthier than their nutritional composition suggests.
- Consumers may struggle to identify declared allergens and understand serving sizes.

LabelLens aims to bridge this information gap.

## Our Solution

Users can upload or capture an image of a packaged food label. LabelLens processes the label and presents its information through an easy-to-understand interface.

### Key Features

- **AI-Powered Label Scanning:** Extracts information from packaged food labels using Sarvam Document AI.
- **Nutrition Breakdown:** Displays energy, protein, carbohydrates, sugars, fats, saturated fat, and sodium.
- **Smart Serving Calculations:** Presents nutritional values per 100g, per serving, and per pack where the required label information is available.
- **Ingredient Detective:** Explains ingredients in accessible language.
- **Allergen Awareness:** Identifies allergens declared on the product label.
- **Marketing vs Reality:** Helps users understand product claims alongside the nutritional information.
- **Fitness Insights:** Provides accessible nutrition context for people trying to make informed food choices.

## Built With

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Document Processing | Sarvam Document AI |
| AI Analysis | Sarvam 105B Conversations |
| Language | Python, JavaScript |

## How Sarvam AI Powers LabelLens

Sarvam AI is central to the application's processing pipeline.

1. **Document AI:** Processes uploaded food-label images and extracts their text.
2. **Sarvam 105B Conversations:** Interprets the extracted information and generates explanations about ingredients, allergens, product claims, and nutrition.
3. **Deterministic Nutrition Processing:** Extracted nutritional values are parsed and calculated by the backend to avoid relying on AI-generated numerical estimates.

## How It Works

1. Upload or capture a packaged food label.
2. The FastAPI backend receives the image.
3. Sarvam Document AI extracts the label content.
4. The backend processes nutritional tables and serving information.
5. Sarvam 105B interprets the extracted text.
6. LabelLens displays the results in an easy-to-understand interface.

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js and npm
- A Sarvam AI API key

### 1. Clone the Repository

```bash
git clone https://github.com/Bot-Rishabh/LabelLens.git
cd LabelLens
```

### 2. Configure the Backend

Create and activate a virtual environment:

```bash
python -m venv .venv
```

On Windows:

```powershell
.venv\Scripts\activate
```

Install the backend dependencies:

```bash
pip install -r backend/requirements.txt
```

Create a `.env` file in the project root:

```env
SARVAM_API_KEY=your_sarvam_api_key
```

Never commit your actual API key.

Start the backend from the project root:

```bash
python -m uvicorn backend.main:app --reload --port 8000
```

### 3. Configure the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local development URL displayed by Vite, usually:

```text
http://localhost:5173
```

## Project Structure

```text
LabelLens/
│
├── backend/
│   ├── main.py
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── ...
│
├── .env.example
├── .gitignore
└── README.md
```

## Important Notes

- Nutrition information is extracted from the product label wherever available.
- Serving and pack calculations depend on the information declared by the manufacturer.
- When labels contain ambiguous or alternative values, results may require additional interpretation.
- Allergen information reflects declared label content and should not be treated as a guarantee of product safety.
- LabelLens is an informational tool, not a medical or dietary diagnostic system.

## Future Improvements

- Improved handling of ambiguous nutritional values.
- Better support for diverse food-label layouts.
- Multilingual explanations.
- Voice-based interaction and accessibility.
- Improved mobile connectivity and user experience.

## Project

**LabelLens – Look Beyond the Label**

Built using Sarvam AI for the Sarvam Hackathon.