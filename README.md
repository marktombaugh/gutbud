# 🥑 gutbud – Probiotic Vegetable Diary & Gut Health Auditor

**gutbud** is a mobile-responsive web app designed around Dr. Tim Spector's (Zoe) microbiome research principles. Instead of restrictive calorie counting, gutbud focuses on **food quality and biodiversity**.

---

## 🌟 Key Features

1. **🌿 Rolling 7-Day Plant Biodiversity Wheel:** Target 30+ unique plant species per week (vegetables, fruits, nuts, seeds, whole grains, legumes, herbs, spices, coffee, tea, EVOO, dark chocolate).
2. **🧪 Daily Probiotic Tracker:** Target 3+ unique live fermented foods daily (Kimchi, Kefir, Kombucha, Sauerkraut, Live Yogurt, Miso, Tempeh).
3. **🛡️ UPF Risk Audit:** Automatically flag Ultra-Processed Foods (UPFs) containing industrial emulsifiers, artificial sweeteners, and hyper-palatable additives.
4. **🫐 Polyphenol Rewards:** Highlighting deeply colored or bitter superfoods with high polyphenol scores (0-10).
5. **🌙 Gut Rest Fasting Toggle:** Log 12–14 hour overnight Time-Restricted Eating (TRE) windows.
6. **🤖 Natural Language AI Parsing:** Powered by Google Gemini API structured output mode for seamless text logging.

---

## 🚀 Quick Start (Local Development)

### 1. Install Dependencies
```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Copy `.env.example` to `.env` and add your Gemini API Key:
```bash
cp .env.example .env
```
*(Note: If no API key is provided, gutbud automatically uses an intelligent local heuristic parser so you can test immediately!)*

### 3. Run the Server
```bash
uvicorn app.main:app --reload --port 8000
```
Open [http://localhost:8000](http://localhost:8000) in your browser.

---

## 🐳 Docker Deployment (Linux VPS)

gutbud is pre-configured with multi-stage Docker builds and volume persistence for your remote VPS.

```bash
docker-compose up -d --build
```
The application will run on port `8000` with SQLite database state persisted in `gutbud_data`.
