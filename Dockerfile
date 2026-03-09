FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/

# Create data directories
RUN mkdir -p /app/data/stores /app/data/views

# Expose Gradio default port
EXPOSE 7860

# Run the application
CMD ["python", "-m", "app.main"]
