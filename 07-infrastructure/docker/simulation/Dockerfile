FROM python:3.13-slim
WORKDIR /workspace/simulation
COPY 04-simulation-engine/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY 04-simulation-engine /workspace/simulation
ENV PYTHONPATH=/workspace/simulation/src
CMD ["python", "examples/run_chaos_demo.py"]
