"""GPU availability detection with CPU fallback (task 1.5 / deployment spec)."""
import logging

log = logging.getLogger("karao.gpu")
_device: str | None = None


def device() -> str:
    """Return "cuda" when a GPU is usable, else "cpu" (logged as a warning)."""
    global _device
    if _device is None:
        try:
            import torch
            if torch.cuda.is_available():
                _device = "cuda"
                log.info("GPU available: %s", torch.cuda.get_device_name(0))
            else:
                _device = "cpu"
        except Exception as exc:  # torch missing or CUDA init failure
            log.warning("GPU probe failed (%s)", exc)
            _device = "cpu"
        if _device == "cpu":
            log.warning(
                "No usable GPU detected - falling back to CPU. "
                "Stem separation and alignment will be much slower."
            )
    return _device
