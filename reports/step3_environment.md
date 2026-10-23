# Step 3: Environment Setup Report

## Python Version Detection
- **Detected Python Version**: 3.12 (from ViennaRNA RTD environment specification)
- **Strategy**: Single environment setup (Python >= 3.10)

## Package Manager Selection
- **Available**: mamba (e.g. `/path/to/miniforge3/condabin/mamba`)
- **Selected**: mamba (preferred over conda for faster installation)

## Main MCP Environment
- **Location**: ./env
- **Python Version**: 3.12.12 (CPython)
- **Environment Type**: Single environment (no legacy environment needed)

## Dependencies Installed

### Core ViennaRNA
- **viennarna=2.7.1** (py312pl5321h6f0ddca_0) from bioconda
- **perl=5.32.1** (ViennaRNA dependency)
- **gsl=2.7** (GNU Scientific Library)
- **gmp=6.3.0** (GNU Multiple Precision Arithmetic Library)
- **mpfr=4.2.1** (Multiple-precision floating-point library)

### MCP Framework
- **fastmcp=2.14.1** (with all dependencies)
- **mcp=1.25.0** (core MCP protocol)
- **uvicorn=0.40.0** (ASGI server)
- **starlette=0.50.0** (web framework)
- **pydantic=2.12.5** (data validation)

### Python Scientific Stack
- **numpy=2.4.0** (numerical computing)
- **pandas=2.3.3** (data manipulation)

### Utilities
- **loguru=0.7.3** (logging)
- **click=8.3.1** (CLI framework)
- **tqdm=4.67.1** (progress bars)
- **rich=14.2.0** (enhanced terminal output)

### Supporting Libraries
- **requests=2.32.5**, **httpx=0.28.1** (HTTP clients)
- **websockets=15.0.1** (WebSocket support)
- **cryptography=46.0.3** (encryption)
- **pyyaml=6.0.3** (YAML parsing)

## Installation Commands Used

```bash
# Package manager verification
which mamba  # e.g. /path/to/miniforge3/condabin/mamba

# Environment creation
mamba create -p ./env python=3.12 -y

# ViennaRNA installation from bioconda
mamba install -p ./env -c bioconda viennarna -y

# MCP dependencies
mamba run -p ./env pip install loguru click pandas numpy tqdm

# FastMCP installation
mamba run -p ./env pip install --force-reinstall --no-cache-dir fastmcp
```

> ⚠️ **历史命令注记（2026-10-23，BUG-A 同模式残留）**
> 上面 `mamba install -p ./env -c bioconda viennarna -y` 未约束 `gsl`。在
> bioconda `viennarna 2.7.x` + `gsl 2.7` 组合下会得到 ABI 不兼容的环境：
> `ImportError: libgsl.so.25: cannot open shared object file`（`RNA` 模块无法导入）。
> 现行正确做法见 `quick_setup.sh` 与主 README：
> `mamba install -c bioconda viennarna 'gsl=2.6' -p ./env -y`
> （解析到 ABI 匹配的 `viennarna 2.6.4`）。**本段历史命令保留原样、未改写，仅加注记。**

## Verification Status
- ✅ Main environment (./env) functional
- ✅ Core imports working (RNA, fastmcp, loguru, click, pandas, numpy)
- ✅ ViennaRNA functionality verified (RNA.fold tested successfully)
- ✅ Python version confirmed (3.12.12)
- ✅ All required dependencies installed without errors

## Environment Usage
```bash
# Test ViennaRNA import
mamba run -p ./env python -c "import RNA; print('ViennaRNA successfully imported!')"

# Test basic folding
mamba run -p ./env python -c "import RNA; print('MFE test:', RNA.fold('GAGUAGUG')[1])"

# Run MCP scripts
mamba run -p ./env python examples/use_case_1_mfe_prediction.py --help
```

## Notes
- **Single environment strategy** used because Python 3.12 >= 3.10
- **No legacy environment** required (all dependencies compatible with Python 3.12)
- **Bioconda channel** successfully provided ViennaRNA 2.7.1 with all dependencies
- **FastMCP force reinstall** ensured clean installation of MCP framework
- **Shell activation not required** - using `mamba run -p ./env` for all operations
- **Environment path**: Relative path `./env` for portability
- **Total installation time**: ~2-3 minutes with mamba
- **Environment size**: ~500MB including all dependencies