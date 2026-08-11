# Project Rules & Architecture

## Tech Stack (Python Lane)
- Language: Python 3.10+
- Framework: FastAPI
- Authentication: Supabase (using `supabase` PyPi package)
- Documentation: Built-in Swagger UI at `/docs`

## Strict Rules
1. NEVER hardcode API keys or URLs. Always use `.env` and `os.getenv()`.
2. Ensure the `.env` file is in `.gitignore`.
3. Strict Status Codes to follow:
   - 201: Successful Signup.
   - 200: Successful Login or Data Read.
   - 204: Successful Logout.
   - 400: Missing inputs (Bad Request).
   - 401: Missing, incorrect, or expired tokens.
4. Code Documentation: Every time you implement a stage from `SPECS.md`, you must add a prominent section comment (e.g., # --- Stage 1: Open Auth ---) in the code. Additionally, write concise, explanatory inline comments to interpret the logic and flow of the endpoints.
5. If you face any connection error or missing keys, DO NOT hallucinate code. Stop and write the error in `BLOCKED.md`.