FROM python:3.13-slim
WORKDIR /workspace/optimizer
COPY 03-optimization-engine/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY 03-optimization-engine /workspace/optimizer
ENV PYTHONPATH=/workspace/optimizer/src
CMD ["python", "examples/run_sample_depot.py"]
