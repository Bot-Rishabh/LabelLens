
import { useEffect, useRef, useState } from "react";
import "./App.css";

function App() {
  const cameraRef = useRef(null);
  const galleryRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [language, setLanguage] = useState("EN");
  const [nutritionBasis, setNutritionBasis] = useState("serving");

  const API_URL =
    (import.meta.env.VITE_API_URL || `http://${window.location.hostname}:8000`).replace(/\/$/, "");

  useEffect(() => {
    return () => {
      if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  // ==========================================
  // NUTRITION DATA FROM THE CURRENT BACKEND
  // ==========================================

  // Backend response shape:
  // data.analysis.nutrition
  // data.analysis.serving_size_g
  // data.analysis.pack_size_g
  // data.nutrition_options.available / per_100g / per_serving / per_pack
  const nutritionOptions = analysis?.nutrition_options || {};

  const availableViews = (nutritionOptions.available || []).map(
    (option) => option.id
  );

  const servingGrams = analysis?.analysis?.serving_size_g ?? null;
  const packWeightGrams = analysis?.analysis?.pack_size_g ?? null;

  const nutritionViews = {
    per_100g: nutritionOptions.per_100g || {},
    per_serving: nutritionOptions.per_serving || {},
    per_pack: nutritionOptions.per_pack || {},
  };

  const nutrition =
    nutritionViews[nutritionBasis] || nutritionViews.per_100g;

  const formatValue = (value, unit) => {
    if (value === null || value === undefined || value === "") {
      return "—";
    }

    const numeric = Number(value);

    if (!Number.isFinite(numeric)) {
      return "—";
    }

    return `${Number(numeric.toFixed(2))} ${unit}`;
  };

  const handleFile = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    if (!["image/jpeg", "image/png"].includes(file.type)) {
      setError("Please select a JPG or PNG image.");
      return;
    }

    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }

    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setAnalysis(null);
    setError("");
  };

  const removeFile = () => {
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
    }

    setSelectedFile(null);
    setPreviewUrl(null);
    setAnalysis(null);
    setError("");

    if (cameraRef.current) cameraRef.current.value = "";
    if (galleryRef.current) galleryRef.current.value = "";
  };

  const analyzeLabel = async () => {
    if (!selectedFile) {
      setError("Please select a food label image first.");
      return;
    }

    setLoading(true);
    setError("");
    setAnalysis(null);

    const formData = new FormData();
    formData.append("file", selectedFile);

    try {
      const response = await fetch(`${API_URL}/analyze`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to analyze this label."
        );
      }

      if (!data.success || !data.analysis) {
        throw new Error("The AI did not return an analysis.");
      }

      console.log("RAW SARVAM RESPONSE:", data);
      console.log("RAW NUTRITION:", data.analysis.nutrition);
      console.log("SERVING BASIS:", data.analysis.serving_basis);

      setAnalysis(data);

      const views = (data.nutrition_options?.available || []).map(
        (option) => option.id
      );

      setNutritionBasis(
        views.includes("per_serving")
          ? "per_serving"
          : "per_100g"
      );

      console.log("AVAILABLE NUTRITION VIEWS:", views);
      console.log(
        "SELECTED NUTRITION:",
        data.nutrition_options?.per_serving ||
          data.nutrition_options?.per_100g
      );
    } catch (err) {
      console.error("LabelLens analysis error:", err);

      setError(
        err.message ||
        "Could not connect to LabelLens. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  const resetAnalysis = () => {
    removeFile();
  };

  const nutritionItems = [
    {
      name: "Protein",
      value: nutrition.protein_g,
      unit: "g",
      icon: "◈",
    },
    {
      name: "Total fat",
      value: nutrition.total_fat_g,
      unit: "g",
      icon: "◉",
    },
    {
      name: "Carbohydrates",
      value: nutrition.carbohydrates_g,
      unit: "g",
      icon: "◇",
    },
    {
      name: "Sodium",
      value: nutrition.sodium_mg,
      unit: "mg",
      icon: "◎",
    },
    {
      name: "Saturated fat",
      value: nutrition.saturated_fat_g,
      unit: "g",
      icon: "◉",
    },
    {
      name: "Dietary fibre",
      value: nutrition.dietary_fiber_g,
      unit: "g",
      icon: "✧",
    },
    {
      name: "Total sugar",
      value: nutrition.sugar_g,
      unit: "g",
      icon: "◇",
    },
    {
      name: "Added sugar",
      value: nutrition.added_sugar_g,
      unit: "g",
      icon: "◇",
    },
  ];

  return (
    <div className="app-shell">

      {/* Header */}
      <header className="topbar">
        <div className="brand">
          <div className="brand-icon">◈</div>

          <div>
            <h1>LabelLens</h1>
            <p>Look Beyond the Label</p>
          </div>
        </div>

        <select
          className="language-select"
          value={language}
          onChange={(e) => setLanguage(e.target.value)}
          aria-label="Choose language"
        >
          <option value="EN">◎ EN</option>
          <option value="HI">हिन्दी</option>
          <option value="BN">বাংলা</option>
          <option value="TA">தமிழ்</option>
          <option value="OR">ଓଡ଼ିଆ</option>
        </select>
      </header>

      <main className="main-content">

        {/* Hero */}
        <div className="eyebrow">
          ✧ AI FOOD LABEL INTELLIGENCE
        </div>

        <h2 className="hero-title">
          Know what you're
          <br />
          really eating.
        </h2>

        <p className="hero-description">
          Scan a label to see what's inside, in plain language.
        </p>

        {/* Scanner */}
        <section className="scanner-card">

          <div className="scanner-visual">
            <div className="scan-corners">
              <span>▣</span>

              <div className="scan-lines">
                <span></span>
                <span></span>
                <span></span>
                <span></span>
              </div>

              <small>Nutrition Facts</small>
              <strong>━━━━━━</strong>
              <strong>━━━━</strong>
              <strong>━━━━━━</strong>
              <strong>━━━━</strong>
              <strong>━━━━━━</strong>
            </div>
          </div>

          <button
            className="scan-button"
            onClick={() => cameraRef.current?.click()}
            disabled={loading}
          >
            <span>▣</span> Scan with camera
          </button>

          <button
            className="upload-button"
            onClick={() => galleryRef.current?.click()}
            disabled={loading}
          >
            <span>▧</span> Upload from gallery
          </button>

          <input
            ref={cameraRef}
            type="file"
            accept="image/jpeg,image/png"
            capture="environment"
            hidden
            onChange={handleFile}
          />

          <input
            ref={galleryRef}
            type="file"
            accept="image/jpeg,image/png"
            hidden
            onChange={handleFile}
          />

          {/* Preview */}
          {previewUrl && (
            <div className="upload-preview">

              <img
                src={previewUrl}
                alt="Selected food label"
              />

              <p>{selectedFile?.name}</p>

              <button
                onClick={removeFile}
                disabled={loading}
              >
                Remove image
              </button>

              <button
                className="analyze-button"
                onClick={analyzeLabel}
                disabled={loading}
              >
                {loading
                  ? "Analysing your label..."
                  : "✦ Analyse this label"}
              </button>

            </div>
          )}

        </section>

        {/* Loading */}
        {loading && (
          <section className="status-card">
            <div className="loading-spinner"></div>

            <strong>Reading your food label...</strong>

            <p>
              Sarvam AI is extracting and analysing
              the information. This may take a little while.
            </p>
          </section>
        )}

        {/* Error */}
        {error && (
          <section className="error-card">
            <strong>Something went wrong</strong>
            <p>{error}</p>

            <button
              onClick={analyzeLabel}
              disabled={loading || !selectedFile}
            >
              Try again
            </button>
          </section>
        )}

        {/* Analysis Results */}
        {analysis && (
          <section className="results-section">

            <div className="results-heading">
              <div>
                <div className="eyebrow">
                  ✧ YOUR LABEL REPORT
                </div>

                <h3>Here's what we found.</h3>
              </div>

              <span className="success-icon">✓</span>
            </div>

            {/* Product */}
            <div className="result-product">
              <div className="result-product-icon">◈</div>

              <div>
                <strong>
                  {analysis.analysis.product_name || "Product analysed"}
                </strong>
                <p>{analysis.filename}</p>
              </div>
            </div>

            {/* Nutrition Dashboard */}
            <section className="nutrition-dashboard">

              <div className="dashboard-heading">
                <div className="eyebrow">
                  ✧ NUTRITION BREAKDOWN
                </div>

                <h3>Nutrition at a glance</h3>
              </div>

              {/* Dynamic nutrition-basis switch */}
              {availableViews.length > 1 && (
                <div className="serving-switch">
                  {availableViews.map((view) => {
                    const label = view === "per_100g"
                      ? "Per 100 g"
                      : view === "per_serving"
                        ? `Per serving (${servingGrams} g)`
                        : view === "per_pack"
                          ? `Per pack (${packWeightGrams} g)`
                          : view;
                    return (
                      <button
                        key={view}
                        className={nutritionBasis === view ? "selected" : ""}
                        onClick={() => setNutritionBasis(view)}
                      >
                        {label}
                      </button>
                    );
                  })}
                </div>
              )}


              {/* Calories */}
              <div className="energy-card">
                <span>ENERGY</span>

                <strong>
                  {formatValue(nutrition.energy_kcal, "kcal")}
                </strong>

                <small>
                  {nutritionBasis === "per_100g"
                    ? "Per 100 g"
                    : nutritionBasis === "per_serving"
                      ? `Per ${servingGrams} g serving`
                      : `Per pack (${packWeightGrams} g)`}
                </small>
              </div>

              {/* Nutrient cards */}
              <div className="nutrition-grid">

                {nutritionItems.map((item) => (
                  <div
                    className="nutrient-card"
                    key={item.name}
                  >
                    <span className="nutrient-icon">
                      {item.icon}
                    </span>

                    <strong>
                      {formatValue(item.value, item.unit)}
                    </strong>

                    <small>{item.name}</small>
                  </div>
                ))}

              </div>

              {/* Macronutrient Visualisation */}
              <section className="macro-section">
                <div className="macro-heading">
                  <h3>Macronutrient breakdown</h3>
                  <span>
                    {nutritionBasis === "per_100g"
                      ? "Per 100 g"
                      : nutritionBasis === "per_serving"
                        ? `Per ${servingGrams} g`
                        : `Per pack (${packWeightGrams} g)`}
                  </span>
                </div>

                {[
                  {
                    name: "Protein",
                    value: nutrition.protein_g,
                    color: "#4D9270",
                  },
                  {
                    name: "Carbohydrates",
                    value: nutrition.carbohydrates_g,
                    color: "#D5A34D",
                  },
                  {
                    name: "Fat",
                    value: nutrition.total_fat_g,
                    color: "#D47D67",
                  },
                ].map((item) => {
                  const macroValues = [
                    nutrition.protein_g,
                    nutrition.carbohydrates_g,
                    nutrition.total_fat_g,
                  ];

                  const total = macroValues.reduce(
                    (sum, value) =>
                      sum + (
                        value !== null &&
                        value !== undefined &&
                        Number.isFinite(Number(value))
                          ? Number(value)
                          : 0
                      ),
                    0
                  );

                  const validValue =
                    item.value !== null &&
                    item.value !== undefined &&
                    Number.isFinite(Number(item.value));

                  const amount = validValue
                    ? Number(item.value)
                    : null;

                  const percentage =
                    validValue && total > 0
                      ? (Number(item.value) / total) * 100
                      : 0;

                  return (
                    <div className="macro-item" key={item.name}>
                      <div className="macro-label">
                        <strong>{item.name}</strong>
                        <span>
                          {amount === null
                            ? "—"
                            : `${Number(amount.toFixed(2))} g`}
                        </span>
                      </div>

                      <div className="macro-track">
                        <div
                          className="macro-fill"
                          style={{
                            width: `${percentage}%`,
                            backgroundColor: item.color,
                          }}
                        />
                      </div>
                    </div>
                  );
                })}

                <p className="macro-note">
                  Bars show each macronutrient's share of the combined
                  protein, carbohydrate and fat weight.
                </p>
              </section>

            </section>

            {/* Ingredients */}
            <section className="detail-card">
              <h3>Ingredient detective</h3>

              <div className="ingredient-list">
                {analysis.analysis.ingredients?.length > 0 ? (
                  analysis.analysis.ingredients.map(
                    (ingredient, index) => (
                      <span
                        key={index}
                        className="ingredient-tag"
                      >
                        {ingredient}
                      </span>
                    )
                  )
                ) : (
                  <p>Ingredient information unavailable.</p>
                )}
              </div>
            </section>

            {/* Allergens */}
            <section className="detail-card">
              <h3>Declared allergens</h3>

              <div className="allergen-list">
                {analysis.analysis.allergens?.length > 0 ? (
                  analysis.analysis.allergens.map(
                    (allergen, index) => (
                      <span
                        key={index}
                        className="allergen-tag"
                      >
                        {allergen}
                      </span>
                    )
                  )
                ) : (
                  <p>
                    No allergens explicitly identified in the extracted text.
                  </p>
                )}
              </div>
            </section>

            {/* Marketing claims */}
            <section className="detail-card">
              <h3>Marketing vs reality</h3>

              {analysis.analysis.marketing_claims?.length > 0 ? (
                analysis.analysis.marketing_claims.map(
                  (claim, index) => (
                    <p
                      key={index}
                      className="observation-item"
                    >
                      ✦ {claim}
                    </p>
                  )
                )
              ) : (
                <p>No specific marketing claims identified.</p>
              )}
            </section>

            {/* Fitness insight */}
            <section className="insight-card">
              <div className="analysis-card-heading">
                ✦ AI FITNESS INSIGHT
              </div>

              <p>
                {analysis.analysis.fitness_insight}
              </p>

              {analysis.analysis.key_observations?.map(
                (observation, index) => (
                  <p
                    key={index}
                    className="observation-item"
                  >
                    • {observation}
                  </p>
                )
              )}
            </section>

            {/* Extracted text */}
            <details className="extracted-details">
              <summary>
                View extracted label text
              </summary>

              <pre>{analysis.extracted_text}</pre>
            </details>

            <button
              className="new-scan-button"
              onClick={resetAnalysis}
            >
              + Scan another product
            </button>

          </section>
        )}

        {/* Recently scanned */}
        {!analysis && !loading && (
          <section className="recent-section">

            <div className="section-heading">
              <h3>Recently scanned</h3>
            </div>

            <div className="empty-state">
              <div className="empty-icon">◈</div>

              <strong>No products scanned yet</strong>

              <p>
                Your scanned products will appear here.
                Start by scanning your first food label!
              </p>
            </div>

          </section>
        )}

        {/* Compare */}
        <button
          className="compare-card"
          onClick={() =>
            alert("Product comparison is coming soon!")
          }
        >
          <span className="compare-icon">⇄</span>

          <span className="compare-text">
            <strong>Compare Products</strong>
            <small>See two labels side by side.</small>
          </span>

          <span>›</span>
        </button>

      </main>

      {/* Bottom Navigation */}
      <nav className="bottom-nav">
        {[
          ["Home", "⌂"],
          ["History", "◷"],
          ["Saved", "♡"],
          ["Profile", "♙"],
        ].map(([name, icon]) => (
          <button
            key={name}
            className={
              name === "Home"
                ? "nav-item active"
                : "nav-item"
            }
            onClick={() => {
              if (name !== "Home") {
                alert(`${name} section is coming soon!`);
              }
            }}
          >
            <span>{icon}</span>
            <small>{name}</small>
          </button>
        ))}
      </nav>

    </div>
  );
}

export default App;
