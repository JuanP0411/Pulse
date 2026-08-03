from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Target

SEED_TARGETS: list[tuple[str, str]] = [
    ("Google", "https://www.google.com"),
    ("GitHub", "https://github.com"),
    ("Cloudflare", "https://www.cloudflare.com"),
    ("Wikipedia", "https://www.wikipedia.org"),
    ("HTTPBin", "https://httpbin.org/get"),
    ("JSONPlaceholder", "https://jsonplaceholder.typicode.com/posts/1"),
    ("OpenStreetMap", "https://www.openstreetmap.org"),
    ("Mozilla", "https://www.mozilla.org"),
    ("Python.org", "https://www.python.org"),
    ("React", "https://react.dev"),
    ("Kubernetes", "https://kubernetes.io"),
    ("Docker Hub", "https://hub.docker.com"),
    ("npm", "https://www.npmjs.com"),
    ("Azure Status", "https://status.azure.com"),
    ("AWS", "https://aws.amazon.com"),
    ("Stripe API", "https://api.stripe.com/healthcheck"),
    ("Discord API", "https://discord.com/api/v10/gateway"),
    ("Reddit", "https://www.reddit.com"),
]


def seed_targets(db: Session) -> int:
    created = 0
    for name, url in SEED_TARGETS:
        exists = db.scalar(select(Target).where(Target.url == url))
        if exists is None:
            db.add(Target(name=name, url=url, is_active=True, last_status="unknown"))
            created += 1
    if created:
        db.commit()
    return created
