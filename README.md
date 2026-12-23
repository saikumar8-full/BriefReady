# BriefReady — Round 2 MVP

**Clarity before commitment.** BriefReady turns vague client requests into structured, reviewable project briefs.

## What works in this prototype
- Paste a client request and optionally name the project.
- Analyze explicit requirements and preserve evidence snippets from the original message.
- Flag ambiguous wording and identify likely information gaps.
- Generate client clarification questions and a suggested deliverables checklist.
- Generate an editable project brief.
- Copy the brief/questions and export the brief through the browser print dialog (choose Save as PDF).
- Health endpoint: `/api/health`.

## Important product transparency
This Round 2 prototype uses deterministic, rule-based extraction. It is not represented as a general-purpose AI model. It only marks detected text as confirmed when it finds matching evidence. Missing fields are prompts to clarify, not claims that the client did not provide information elsewhere.

## Run locally (Windows PowerShell)
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```
Open http://127.0.0.1:8000

## Deploy on Render
1. Push this folder to a public GitHub repository.
2. In Render, choose **New → Web Service** and connect the repository.
3. Render can detect `render.yaml`; alternatively set:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
4. Deploy and verify `/api/health` returns `{"status":"ok",...}`.
5. Open the root URL in an incognito/private window and test the sample request.

## Round 3 commitments
1. Evidence-backed requirement intelligence: richer evidence mapping and confidence/explanation for every extracted item.
2. Interactive clarification loop: accept client answers and update the structured brief.
3. Scope change detection: compare a revised request against the previous brief and identify added, removed and changed requirements.

## Before submission
- Replace placeholder team/participant details in the updated PDF.
- Add the real public demo URL and repository URL.
- Test on a second browser/device.
- Do not claim any feature that has not been tested.
