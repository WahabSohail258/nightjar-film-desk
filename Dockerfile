FROM python:3.14.4-slim AS model
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && install -d -o 10001 -g 10001 /model
COPY model_tool.py /app/model_tool.py
USER 10001:10001
ENTRYPOINT ["python", "-B", "/app/model_tool.py"]
CMD ["serve", "/model"]

FROM python:3.14.4-slim AS desk
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY nightjar/ nightjar/
COPY partner/ partner/
COPY examples/ examples/
COPY legacy/ legacy/
COPY tests/ tests/
COPY --chmod=755 desk counter clerk.py correspondent examiner ./
RUN install -d -o 10001 -g 10001 /state /lab
USER 10001:10001
ENV DESK_STATE=/state DESK_AGENT_LOG=/state/agent-runs.jsonl DESK_HTTP_PORT=8766 DESK_CATALOG=/config/card.json \
    DESK_IDENTITIES=/config/identities.json DESK_PARTNER=http://127.0.0.1:8765
CMD ["/app/counter"]
