# MCP server image. Build from the repo root:
#   docker build -f mcp_server/Dockerfile .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /srv

COPY mcp_server/requirements.txt .
RUN pip install -r requirements.txt

COPY mcp_server ./mcp_server

RUN useradd --create-home --uid 10001 appuser
USER appuser

ENV MCP_TRANSPORT=streamable-http \
    MCP_HOST=0.0.0.0 \
    MCP_PORT=8001
EXPOSE 8001

# TCP check: the MCP endpoint needs an MCP handshake, so a plain GET is not meaningful.
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD python -c "import socket; socket.create_connection(('localhost', 8001), 2).close()"

CMD ["python", "-m", "mcp_server.server"]
