import datetime
import uuid

import jwt
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

from routers import admin, analysis, interview
from routers.deps import SECRET

app = FastAPI(docs_url=None)
app.include_router(admin.router)
app.include_router(interview.router)
app.include_router(analysis.router)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui() -> HTMLResponse:
    html = get_swagger_ui_html(openapi_url="/openapi.json", title=app.title)
    dark_css = """
    <style>
      body { background-color: #1a1a1a; }
      .swagger-ui { filter: invert(88%) hue-rotate(180deg); }
      .swagger-ui .highlight-code,
      .swagger-ui .microlight { filter: invert(100%) hue-rotate(180deg); }
      .swagger-ui img { filter: invert(100%) hue-rotate(180deg); }
    </style>
    """
    patched = html.body.decode().replace("</head>", f"{dark_css}</head>")
    return HTMLResponse(patched)


@app.get("/")
async def root():
    return "ROOT"


@app.post("/session")
async def create_session():
    session_id = str(uuid.uuid4())
    token = jwt.encode(
        {
            "session_id": session_id,
            "exp": datetime.datetime.now() + datetime.timedelta(hours=1),
        },
        SECRET,
        algorithm="HS256",
    )
    return {"token": token}
