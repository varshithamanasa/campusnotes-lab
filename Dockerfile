FROM python:3.12-slim
WORKDIR /lab
COPY app.py .
USER nobody
ENV LAB_HOST=0.0.0.0 PYTHONUNBUFFERED=1
CMD ["python", "app.py"]
