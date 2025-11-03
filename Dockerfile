FROM python:3.10-slim

WORKDIR /sadly_did_not_get_it_at_the_interview

RUN apt-get update && apt-get install -y curl && apt-get clean
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
