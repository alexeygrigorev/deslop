# deslop training image for pgx2 (GB10, sm_121, aarch64, CUDA 13).
# Build: docker build -t deslop-train ~/deslop/scripts/train
FROM nvcr.io/nvidia/pytorch:25.11-py3

ENV PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HUB_OFFLINE=1 \
    TOKENIZERS_PARALLELISM=false

# The NGC image pins torch and friends through PIP_CONSTRAINT; keep it so pip never replaces the NGC torch build.
RUN pip install \
    transformers==5.27.0 \
    peft==0.22.0 \
    trl==1.20.0 \
    accelerate==1.16.0 \
    datasets==5.2.0 \
    flash-linear-attention==0.6.1

# causal-conv1d has no aarch64/cu130 wheel; build it for sm_121.
RUN MAX_JOBS=8 TORCH_CUDA_ARCH_LIST="12.1" CAUSAL_CONV1D_FORCE_BUILD=TRUE \
    pip install --no-build-isolation causal-conv1d==1.7.0

# NGC 25.11 ships Triton 3.5.0; fla warns that sm_121 needs Triton >= 3.7.1 (GDN kernels can hit
# illegal memory accesses on older Triton). Training does not use torch.compile, so the newer Triton is safe here.
RUN pip install triton==3.9.0

WORKDIR /work
