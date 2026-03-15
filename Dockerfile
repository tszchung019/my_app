FROM python:3.12-slim

# Prevent Python from writing pyc files
ENV PYTHONDONTWRITEBYTECODE=1

# Ensure Python output is sent directly to terminal
ENV PYTHONUNBUFFERED=1

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update \
    && apt-get install -y build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy dependency file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

# Copy entrypoint first and make it executable before copying project files
# This makes it explicit and easier to spot if the file is missing
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Copy remaining project files
COPY . .

# Expose Django port
EXPOSE 8000

# entrypoint.sh runs first (migrations, superuser, collectstatic)
# then hands off to CMD
ENTRYPOINT ["/entrypoint.sh"]
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]