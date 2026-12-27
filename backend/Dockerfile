FROM python:3.13-slim
WORKDIR /app

# ml adds PyTorch (CPU build). Without it the site runs but cannot grade.
ARG EXTRAS=postgres,ml
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/data/huggingface

# Dependencies first, so a code change does not reinstall them.
COPY pyproject.toml ./
RUN mkdir app && touch app/__init__.py \
 && pip install --extra-index-url https://download.pytorch.org/whl/cpu -e ".[${EXTRAS}]"

COPY alembic.ini ./
COPY migrations migrations
COPY app app

RUN useradd --uid 1000 app && mkdir /data && chown app /data
USER app
VOLUME /data

CMD ["sh", "-c", "alembic upgrade head && python -m app.modules.content.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
