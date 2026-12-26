# Actor-Critic Multi-Agent Code Generator

An autonomous **Actor-Critic multi-agent system** built with Python and the **Google Gemini API** (`google-genai`). It orchestrates a **Writer Agent** and a **QA Judge Agent** in an iterative feedback loop to generate, compile, execute, and validate code across multiple programming languages.

## Architecture & Workflow

1. **Orchestrator (`main.py`):** Manages the iterative feedback loop (up to 5 rounds) between agents and archives verified solutions into user-specified project directories.
2. **Writer Agent (`writter/agent.py`):** Generates or refines source code using real-time web and image search tools (`ddgs`) when external data or visual assets are required.
3. **QA Judge Agent (`judge/agent.py` & `judge/tools.py`):** Uses **Structured Outputs (`Pydantic`)** alongside real local compilers and runtimes to audit syntax, execution output, and requirements before approving:
   * **Python:** Automatically provisions an isolated `.venv` per project, auto-installs missing dependencies via `pip`, and supports automated GUI testing (`--test`).
   * **Compiled Languages:** Compiles and runs **C++** (`g++`), **Java** (`javac`/`java`), and **Rust** (`rustc`).
   * **Databases & Web:** Validates **SQL** scripts using an in-memory SQLite engine, builds self-contained **HTML/CSS/JS/React** apps, and audits **Dockerfiles**.

## Project Structure

```text
actor-critic-code-agent/
├── main.py             # Loop orchestrator and file archiver
├── writter/            # Writer Agent (code generation & web research tools)
│   ├── __init__.py
│   └── agent.py
├── judge/              # QA Judge Agent (compilers, isolated venvs & Pydantic audit)
│   ├── __init__.py
│   ├── agent.py
│   └── tools.py
├── requirements.txt    # Project dependencies
└── .env                # API credentials (excluded from Git)
```

## Setup & Usage

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd actor-critic-code-agent
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_google_ai_studio_api_key
   ```

4. **Run the system:**
   ```bash
   python main.py
   ```
