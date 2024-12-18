@echo on
REM Windows Command Prompt deployment script for Cloud Run

REM Set your Google Cloud project ID
set PROJECT_ID=url-proxy-bcla

REM Enable required APIs
gcloud services enable artifactregistry.googleapis.com
gcloud services enable run.googleapis.com
gcloud services enable cloudbuild.googleapis.com

REM Configure Docker to use Google Cloud credentials
gcloud auth configure-docker us-central1-docker.pkg.dev

REM Create Artifact Registry repository (only needed first time)
gcloud artifacts repositories create url-proxy-repo --repository-format=docker --location=us-central1 --description="URL Encoder Proxy repository"

REM Build the Docker image
docker build -t url-proxy-bcla .

REM Tag the image for Artifact Registry
docker tag url-proxy-bcla us-central1-docker.pkg.dev/url-proxy-bcla/url-proxy-repo/url-proxy:v1

REM Push the image to Artifact Registry
docker push us-central1-docker.pkg.dev/url-proxy-bcla/url-proxy-repo/url-proxy:v1

REM Deploy to Cloud Run
gcloud run deploy url-encoder --image us-central1-docker.pkg.dev/url-proxy-bcla/url-proxy-repo/url-proxy:v1 --platform managed --region us-central1 --allow-unauthenticated

REM Add a pause at the end to see any error messages
pause
