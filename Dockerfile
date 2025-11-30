# Use official Python image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy requirements and source code

COPY check.py /app/check.py
COPY templates/template.html /app/templates/template.html

# Install Flask
RUN pip install flask

# Expose port 8080
EXPOSE 8080

# Run the script
CMD ["python", "check.py"]
