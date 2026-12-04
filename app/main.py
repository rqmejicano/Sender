import json
from fastapi import FastAPI, Request, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from .database import engine, Base, get_db
from .models import Post
from .auth import has_purchased
from .routers import posts, auth_router, subscriptions

Base.metadata.create_all(bind=engine)

app = FastAPI(title="TrailLetter")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

app.include_router(auth_router.router)
app.include_router(posts.router)
app.include_router(subscriptions.router)


@app.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    post_list = db.query(Post).order_by(Post.published_at.desc()).all()
    return templates.TemplateResponse(
        "index.html", {"request": request, "posts": post_list}
    )


@app.get("/posts/{slug}", response_class=HTMLResponse)
def post_detail(
    slug: str,
    request: Request,
    email: str | None = None,
    db: Session = Depends(get_db),
):
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post:
        return HTMLResponse("Post no encontrado", status_code=404)

    geojson = json.loads(post.geojson) if post.geojson else None
    elevation = json.loads(post.elevation_profile) if post.elevation_profile else None
    purchased = has_purchased(email, post.id, db) if email else False

    return templates.TemplateResponse(
        "post_detail.html",
        {
            "request": request,
            "post": post,
            "geojson": json.dumps(geojson) if geojson else "null",
            "elevation": json.dumps(elevation) if elevation else "null",
            "purchased": purchased,
            "email": email or "",
        },
    )


@app.get("/nuevo", response_class=HTMLResponse)
def new_post_page(request: Request):
    return templates.TemplateResponse("new_post.html", {"request": request})


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})