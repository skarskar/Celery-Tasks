FROM python:3.13-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    supervisor \
    # Clean up APT lists to keep the image small
    && rm -rf /var/lib/apt/lists/*

# 1. Create a dedicated non-root user and group
RUN groupadd --system appgroup && useradd --system --gid appgroup appuser

# Install Python dependencies
RUN pip install --upgrade pip && pip install uv
COPY pyproject.toml README.md .
RUN uv sync --no-dev

# INSTALL AWS CLI: Allows for debugging AWS credentials inside the container
RUN uv pip install awscli

# Copy application code
COPY shared/ ./shared/
COPY api/ ./api/
COPY workers/ ./workers/
COPY .env* ./

# Copy supervisor config
COPY supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# 2. Change ownership of the WORKDIR to the non-root user
# This allows the app to write files and ensures Supervisor can read its config
RUN chown -R appuser:appgroup /app

# 3. Switch to the non-root user
# This drops root privileges for the process starting here (supervisord)
USER appuser

# Expose API port
EXPOSE 8000

# Supervisor will now run as 'appuser'
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]