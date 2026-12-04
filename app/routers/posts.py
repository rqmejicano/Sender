import json
from fastapi import (
    APIRouter, Depends, HTTPException, UploadFile, File, Form, Response,
)
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from slugify import slugify

from ..database import get_db
from ..models import Post, User
from ..auth import get_current_user, require_purchase, has_purchased
from ..gpx_utils import parse_gpx
from ..offline_map import build_offline_html

router = APIRouter(tags=["posts"])


@router.post("/api/posts")
async def create_post(
    title: str = Form(...),
    summary: str = Form(""),
    content: str = Form(""),
    difficulty: str = Form("moderada"),
    cover_image_url: str = Form(""),
    gpx_file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    slug = slugify(title)
    if db.query(Post).filter(Post.slug == slug).first():
        raise HTTPException(400, "Ya existe un post con ese título")

    post = Post(
        title=title,
        slug=slug,
        summary=summary,
        content=content,
        difficulty=difficulty,
        cover_image_url=cover_image_url,
        author_id=current_user.id,
    )

    if gpx_file and gpx_file.filename.lower().endswith(".gpx"):
        raw = await gpx_file.read()
        data = parse_gpx(raw)
        post.geojson = data["geojson"]
        post.elevation_profile = data["elevation_profile"]
        post.distance_km = data["distance_km"]
        post.elevation_gain_m = data["elevation_gain_m"]
        post.gpx_raw = raw.decode("utf-8")
        post.offline_html = build_offline_html(
            title=title,
            geojson=json.loads(data["geojson"]),
            elevation=json.loads(data["elevation_profile"]),
        )

    db.add(post)
    db.commit()
    db.refresh(post)
    return RedirectResponse(url=f"/posts/{post.slug}", status_code=303)


@router.get("/api/posts")
def list_posts(db: Session = Depends(get_db)):
    posts = db.query(Post).order_by(Post.published_at.desc()).all()
    return [
        {
            "id": p.id,
            "title": p.title,
            "slug": p.slug,
            "summary": p.summary,
            "distance_km": p.distance_km,
            "elevation_gain_m": p.elevation_gain_m,
            "difficulty": p.difficulty,
            "cover_image_url": p.cover_image_url,
        }
        for p in posts
    ]


@router.get("/api/posts/{slug}/access")
def check_access(slug: str, email: str, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post:
        raise HTTPException(404, "Post no encontrado")
    return {
        "slug": slug,
        "email": email,
        "purchased": has_purchased(email, post.id, db),
        "price_cents": 150,
    }


@router.get("/posts/{slug}/preview.gpx")
def preview_gpx(slug: str, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post or not post.gpx_raw:
        raise HTTPException(404, "Este post no tiene GPX asociado")

    lines = post.gpx_raw.splitlines()
    preview = "\n".join(lines[:40])
    preview += "\n<!-- PREVIEW: compra el acceso para el archivo completo -->\n</gpx>"

    return Response(
        content=preview,
        media_type="application/gpx+xml",
        headers={"Content-Disposition": f'attachment; filename="{slug}-preview.gpx"'},
    )


@router.get("/posts/{slug}/download.gpx")
def download_gpx(slug: str, email: str, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post or not post.gpx_raw:
        raise HTTPException(404, "Este post no tiene GPX asociado")

    require_purchase(email, post.id, db)

    return Response(
        content=post.gpx_raw,
        media_type="application/gpx+xml",
        headers={
            "Content-Disposition": f'attachment; filename="{slug}.gpx"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/posts/{slug}/offline-map")
def offline_map(slug: str, email: str, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.slug == slug).first()
    if not post or not post.offline_html:
        raise HTTPException(404, "Este post no tiene mapa offline generado")

    require_purchase(email, post.id, db)

    return Response(
        content=post.offline_html,
        media_type="text/html",
        headers={
            "Content-Disposition": f'attachment; filename="{slug}-mapa-offline.html"',
            "Cache-Control": "no-store",
        },
    )