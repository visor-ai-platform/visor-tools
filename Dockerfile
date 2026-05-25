# visor-tools image. Runs MCP servers (dataset_catalog over streamable HTTP,
# plus future slurm/storage/vsr_meta servers).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1 \
	PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml /app/
COPY src /app/src
RUN pip install --upgrade pip \
	&& pip install -e . \
	&& useradd --create-home --shell /usr/sbin/nologin visor
USER visor

EXPOSE 8000
# Default to the dataset_catalog MCP server; override per service.
CMD ["uvicorn", "visor_tools.dataset_catalog.server:app", "--host", "0.0.0.0", "--port", "8000"]
