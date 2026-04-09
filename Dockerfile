FROM python:3.11-slim

# Set root workspace for dependency installation
WORKDIR /workspace

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Create directory for secure file uploads
RUN mkdir -p /workspace/uploads && chmod -R 777 /workspace/uploads

# Copy application code
COPY . .

# Set final Working Directory to the application folder
WORKDIR /workspace/AA

EXPOSE 5000
