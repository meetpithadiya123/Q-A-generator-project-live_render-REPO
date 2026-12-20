# StudyPrep

StudyPrep turns course PDFs into a focused set of exam questions and short answers. Upload a PDF in the web interface and the app extracts its text, generates five questions, and asks a Groq-hosted language model to answer them using the document context.

## Features

- Upload a PDF from the browser or drag it onto the upload area.
- Extract text from PDFs with `pypdf`.
- Generate five exam-style questions and concise answers with Groq.
- View generation progress and results in a responsive interface.

## Requirements

- Python 3.10 or later
- A [Groq API key](https://console.groq.com/keys)

## Run locally

1. Clone the repository and enter the project directory:

   ```bash
   git clone https://github.com/meetpithadiya123/Q-A-generator-project-live_render-REPO.git
   cd Q-A-generator-project-live_render-REPO
   ```

2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows PowerShell, activate it with:

   ```powershell
   .venv\Scripts\Activate.ps1
   ```

3. Install the dependencies:

   ```bash
   python -m pip install -r requirements.txt
   ```

4. Set your Groq API key in the environment. The app reads `GROQ_API_KEY` directly; it does not load a `.env` file.

   macOS/Linux:

   ```bash
   export GROQ_API_KEY="your-groq-api-key"
   ```

   Windows PowerShell:

   ```powershell
   $env:GROQ_API_KEY = "your-groq-api-key"
   ```

5. Start the development server:

   ```bash
   uvicorn app:app --reload
   ```

6. Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

Keep your API key private. Never commit it to the repository.

## Deploy to Render

Create a Render **Web Service** connected to this repository and configure:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
- **Environment variable:** `GROQ_API_KEY` — set this to your Groq API key in the Render dashboard.

The app stores upload files under `uploads/`. Progress and results are held in process memory, so run a single app process/instance unless that state is moved to shared storage.

## How it works

1. The browser uploads a PDF to `POST /upload`.
2. FastAPI extracts text from the PDF and starts question-and-answer generation in a background thread.
3. The browser polls `GET /progress` and reads the completed result from `GET /result`.

The Groq model is configured in [`app.py`](app.py). The frontend is in [`templates/index.html`](templates/index.html) and [`static/style.css`](static/style.css).

## Notes and limitations

- PDFs need selectable/extractable text. Scanned pages require OCR, which is not currently included.
- Only a limited portion of extracted text is sent to the model. Very long PDFs may not be represented in full.
- Extracted PDF text is sent to Groq to generate the study set. Avoid uploading documents you are not permitted to share with that service.
- Uploaded files are stored locally in `uploads/`; this project does not currently include automatic upload cleanup.
