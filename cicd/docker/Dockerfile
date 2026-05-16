FROM python:3.13-slim AS builder

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /code

COPY ./requirements.txt /code/requirements.txt

# Create Python virtual env and run in it
RUN python -m venv venv
RUN venv/bin/python -m pip install --no-cache-dir -r requirements.txt

FROM python:3.13-slim

ARG WORKERS=1
ENV WORKERS=${WORKERS}
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /code

COPY --from=builder /code /code
COPY ./app /code/app

ENV PATH="/code/venv/bin:$PATH"

# Create a non-root user to run the application
RUN adduser \
    --disabled-password \
    --gecos "" \
    --shell "/sbin/nologin" \
    --uid 10001 \
    appuser
USER appuser

# Expose the port that the application listens on.
EXPOSE 8080

# Run the application.
CMD fastapi run app/main.py --proxy-headers --port 8080 --workers ${WORKERS}
