FROM condaforge/miniforge3:24.11.3-2

ENV DEBIAN_FRONTEND=noninteractive
WORKDIR /app

# Single env (/app/env): ViennaRNA Python bindings (`import RNA`) + CLI tools from
# bioconda; the server runs tools in-process and jobs use sys.executable.
RUN mamba create -y -p /app/env -c conda-forge -c bioconda \
      python=3.12 pip viennarna=2.7.1 \
    && mamba clean -afy
RUN /app/env/bin/pip install --no-cache-dir \
      fastmcp==2.14.1 "mcp<2" pydantic-settings loguru click pandas numpy tqdm \
    && /app/env/bin/python -c "import RNA; print('ViennaRNA', RNA.__version__)"

COPY --chmod=a+rX src/ ./src/
COPY --chmod=a+rX scripts/ ./scripts/
COPY --chmod=a+rX configs/ ./configs/
COPY --chmod=a+rX examples/ ./examples/

RUN mkdir -p /app/jobs /app/results /app/tmp /app/logs \
    && chmod a+rwx /app/jobs /app/results /app/tmp /app/logs

ENV HOME=/tmp \
    PYTHONUNBUFFERED=1 \
    MPLCONFIGDIR=/tmp/matplotlib \
    PATH=/app/env/bin:$PATH
ENTRYPOINT []
CMD ["/app/env/bin/python", "src/server.py"]
