#!/usr/bin/env bash
###############################################################################
# setup_comfyui.sh
# ─────────────────
# One-shot installer for:
# 1. ComfyUI (main repo + pip deps)
# 2. LTX-Video custom node (huggingface/ComfyUI-LTXVideo)
# 3. LTX-2.3 GGUF model weights
#
# Usage:   bash setup_comfyui.sh
# Run this once from the project root directory.
###############################################################################
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
COMFYUI_DIR="${PROJECT_DIR}/ComfyUI"
MODELS_DIR="${COMFYUI_DIR}/models/ultralytics"   # custom — LTX GGUF lives here
CHECKPOINTS_DIR="${COMFYUI_DIR}/models/checkpoints"

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; NC='\033[0m'

info()  { echo -e "${GREEN}[SETUP]${NC} $*"; }
warn()  { echo -e "${YELLOW}[WARN ]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*" >&2; exit 1; }

###############################################################################
# 1. Clone / update ComfyUI
###############################################################################
info "Setting up ComfyUI ..."
if [ -d "${COMFYUI_DIR}/.git" ]; then
    warn "ComfyUI directory already exists — pulling latest changes."
    cd "${COMFYUI_DIR}" && git pull --ff-only
else
    cd "${PROJECT_DIR}"
    git clone https://github.com/comfyanonymous/ComfyUI.git "${COMFYUI_DIR}"
fi

info "Installing ComfyUI Python dependencies ..."
cd "${COMFYUI_DIR}"
pip install --upgrade pip
pip install -r requirements.txt
info "✓ ComfyUI and core dependencies installed"

###############################################################################
# 2. Clone LTX-Video custom node
###############################################################################
CUSTOM_NODES_DIR="${COMFYUI_DIR}/custom_nodes/ComfyUI-LTXVideo"
info "Setting up ComfyUI-LTXVideo custom node ..."
if [ -d "${CUSTOM_NODES_DIR}" ]; then
    warn "ComfyUI-LTXVideo already present — skipping clone."
else
    git clone https://github.com/Lightricks/ComfyUI-LTXVideo.git "${CUSTOM_NODES_DIR}"
    cd "${CUSTOM_NODES_DIR}"
    pip install -r requirements.txt 2>/dev/null || \
        warn "Node requirements install returned non-zero — manual check recommended"
fi
info "✓ LTX-Video custom node ready"

###############################################################################
# 3. Download LTX-2.3 GGUF model
###############################################################################
mkdir -p "${MODELS_DIR}"
MODEL_FILE="ltx-2_3-768x512-gguf-ltx-23.Q4_0.gguf"
MODEL_PATH="${MODELS_DIR}/${MODEL_FILE}"

# The official LTX-2.3 GGUF release lives under the Lightricks HF org.
HF_BUCKET="https://huggingface.co/Lightricks/LTX-2-3-GGUF/resolve/main"

info "Downloading LTX-2.3 GGUF model to ${MODEL_PATH} ..."
if [ -f "${MODEL_PATH}" ]; then
    warn "Model file already exists — skipping download."
else
    # Install hf_transfer for resumable, fast downloads (optional)
    pip install huggingface_hub[hf_transfer] 2>/dev/null || true

    HF_HUB_ENABLE_HF_TRANSFER=1 huggingface-cli download \
        Lightricks/LTX-2-3-GGUF \
        "${MODEL_FILE}" \
        --local-dir "${MODELS_DIR}" \
        --resume-download true \
        2>/dev/null || \
    {
        warn "huggingface-cli not available — falling back to direct curl."
        curl -L -o "${MODEL_PATH}" "${HF_BUCKET}/${MODEL_FILE}"
    }

    if [ ! -f "${MODEL_PATH}" ]; then
        error "Model download failed. Check the URL and try manually:"
        echo "  huggingface-cli download Lightricks/LTX-2-3-GGUF ${MODEL_FILE} --local-dir ${MODELS_DIR}"
    fi
fi

ls -lh "${MODEL_PATH}"
info "✓ Model file verified at ${MODEL_PATH}"

###############################################################################
# 4. (Optional) Verify ffmpeg is available for video encoding
###############################################################################
if command -v ffmpeg &>/dev/null; then
    info "ffmpeg found: $(ffmpeg -version | head -1)"
else
    warn "ffmpeg not found — you'll need it for video post-processing."
    warn "Install with:  sudo apt-get install -y ffmpeg   (Debian/Ubuntu)"
fi

###############################################################################
# Done!
###############################################################################
echo ""
info "╔══════════════════════════════════════════════════════╗"
info "║  Setup complete!                                    ║"
info "║  ComfyUI dir : ${COMFYUI_DIR}                     "
info "║  Model       : ${MODEL_PATH}   "
info "╚══════════════════════════════════════════════════════╝"
echo ""
info "Next steps:"
info "  1. Start ComfyUI server:"
info "     cd ${COMFYUI_DIR}"
info "     python main.py --listen 127.0.0.1 --port 8188 --disable-metadata"
info "  2. In another terminal, run the video generator:"
info "     python cli.py --prompt 'A cat running in the rain' --duration 5"
echo ""
