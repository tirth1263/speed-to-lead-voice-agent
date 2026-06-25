FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY agent.py crm.py dispatch.py schemas.py leads.json ./

RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["uvicorn", "dispatch:app", "--host", "0.0.0.0", "--port", "8000"]
