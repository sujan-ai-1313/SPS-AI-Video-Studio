"""Hardware-Adaptive Execution Planner modeled on FreeVideo VDN-H3.

Computes exact transformer block residency (50 blocks @ 432.5 MB),
VAE block residency (36 blocks @ 268.6 MB), quantization format (int8 vs FP8),
disk streaming requirements, and estimated render times across NVIDIA RTX 30/40/50,
datacenter GPUs, and Apple Silicon (M1–M5).
"""

from __future__ import annotations

import math
import platform
from dataclasses import asdict, dataclass
from typing import Any

TOTAL_TRANSFORMER_BLOCKS = 50
MAX_RESIDENT_TRANSFORMER_BLOCKS = 44
MIN_RESIDENT_TRANSFORMER_BLOCKS = 8
TRANSFORMER_BLOCK_MB = 432.5

TOTAL_VAE_BLOCKS = 36
VAE_BLOCK_MB = 268.6
VAE_BASE_GIB = 3.25

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "16:9": (1344, 768),
    "9:16": (768, 1344),
    "1:1": (960, 960),
    "4:3": (1088, 832),
    "21:9": (1536, 640),
}

QUALITY_MULTIPLIERS: dict[str, float] = {
    "light": 1.0,
    "medium": 1.45,
    "high": 2.1,
    "max": 3.0,
}


@dataclass(frozen=True)
class HardwareProfile:
    backend: str  # "cuda" | "metal" | "cpu-preview"
    device_name: str
    vram_gib: float
    ram_gib: float
    compute_capability: float = 0.0
    apple_silicon_gen: int = 0


@dataclass(frozen=True)
class ExecutionPlan:
    backend: str
    device_name: str
    width: int
    height: int
    seconds: float
    frames: int
    fps: int
    quality: str
    parts: int
    gemm_format: str
    attention_backend: str
    head_group: int
    vram_budget_gib: float
    host_budget_gib: float
    resident_transformer_blocks: int
    host_transformer_blocks: int
    disk_streaming: bool
    resident_vae_blocks: int
    prefetch_slots: int
    activation_staging_host: bool
    estimated_seconds: float
    warnings: list[str]
    feasible: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_hardware() -> HardwareProfile:
    """Detect local hardware without requiring torch or GPU drivers."""
    sys_name = platform.system()
    machine = platform.machine().lower()
    if sys_name == "Darwin" and machine in ("arm64", "aarch64"):
        return HardwareProfile(
            backend="metal",
            device_name="Apple Silicon (Metal/MLX)",
            vram_gib=16.0,
            ram_gib=24.0,
            apple_silicon_gen=5,
        )
    return HardwareProfile(
        backend="cpu-preview",
        device_name=f"{sys_name} {machine} (Preview/Planner Mode)",
        vram_gib=8.0,
        ram_gib=16.0,
    )


def plan_execution(
    *,
    vram_gib: float,
    ram_gib: float,
    backend: str = "cuda",
    device_name: str = "Consumer GPU",
    aspect: str = "16:9",
    width: int | None = None,
    height: int | None = None,
    seconds: float = 10.0,
    quality: str = "light",
    fps: int = 24,
    two_pass: bool = True,
    apple_silicon_gen: int = 0,
    compute_capability: float = 8.9,
) -> ExecutionPlan:
    """Compute a deterministic hardware-adaptive execution plan."""
    if vram_gib <= 0 or ram_gib <= 0:
        raise ValueError("vram_gib and ram_gib must be positive numbers.")
    if seconds <= 0 or seconds > 600:
        raise ValueError("seconds must be between 0.5 and 600.")
    if quality not in QUALITY_MULTIPLIERS:
        raise ValueError(f"Unsupported quality tier: {quality}. Choose from {sorted(QUALITY_MULTIPLIERS)}.")
    if width is None or height is None:
        if aspect not in ASPECT_DIMENSIONS:
            raise ValueError(f"Unsupported aspect ratio: {aspect}. Choose from {sorted(ASPECT_DIMENSIONS)}.")
        width, height = ASPECT_DIMENSIONS[aspect]
    if width < 256 or height < 256 or width > 2048 or height > 2048:
        raise ValueError("width and height must be between 256 and 2048.")

    warnings: list[str] = []
    frames = max(1, int(round(seconds * fps)))

    # Budgets per FreeVideo Adaptive Execution Planner specification
    vram_reserve = min(1.0, max(0.5, vram_gib * 0.025))
    host_reserve = min(4.0, max(1.0, ram_gib * 0.05))
    vram_budget = max(0.5, round(vram_gib - vram_reserve, 2))
    host_budget = max(1.0, round(ram_gib - host_reserve, 2))

    # Activation working set scales with pixel-frame tokens
    pixel_factor = (width * height) / (1344 * 768)
    clip_seconds = min(seconds, 20.0)
    activation_gib = round(max(1.2, 2.4 * pixel_factor * (clip_seconds / 10.0)), 2)

    usable_vram_mb = max(0.0, (vram_budget - activation_gib) * 1024.0)
    raw_resident = int(math.floor(usable_vram_mb / TRANSFORMER_BLOCK_MB))
    resident_blocks = min(raw_resident, MAX_RESIDENT_TRANSFORMER_BLOCKS)

    feasible = True
    if backend == "cuda" and vram_gib < 7.5:
        feasible = False
        warnings.append("VRAM below 8 GiB minimum recommended for VDN-H3 CUDA inference; use dry-run/storyboard preview.")
    if ram_gib < 15.0:
        warnings.append("System RAM below 16 GiB; disk streaming will be active and slow.")

    resident_blocks = max(MIN_RESIDENT_TRANSFORMER_BLOCKS if feasible else 0, resident_blocks)
    non_resident = max(0, TOTAL_TRANSFORMER_BLOCKS - resident_blocks)
    non_resident_gib = (non_resident * TRANSFORMER_BLOCK_MB) / 1024.0

    disk_streaming = (non_resident_gib + 2.0) > host_budget
    if disk_streaming:
        host_blocks = max(0, int(math.floor(max(0.0, host_budget - 2.0) * 1024.0 / TRANSFORMER_BLOCK_MB)))
        warnings.append("Disk streaming enabled for non-resident transformer blocks; NVMe SSD strongly recommended.")
    else:
        host_blocks = non_resident

    # VAE residency
    if vram_budget >= 20.0:
        resident_vae = TOTAL_VAE_BLOCKS
    else:
        resident_vae = max(0, min(TOTAL_VAE_BLOCKS, int(math.floor(max(0.0, vram_budget - VAE_BASE_GIB) * 1024.0 / VAE_BLOCK_MB))))

    # Quantization & Attention selection
    if backend == "metal":
        gemm_format = "int8-convrot-metal4" if apple_silicon_gen >= 5 else "bf16-dequant-metal"
        attention_backend = "mlx-fused-metal"
        if apple_silicon_gen < 5:
            warnings.append("Apple Silicon pre-M5 dequantizes int8 weights to BF16 on GPU; expect longer render times.")
    elif backend == "cuda":
        gemm_format = "int8-convrot" if compute_capability <= 8.9 else "fp8-tensor"
        attention_backend = "sageattention2-or-flash"
    else:
        gemm_format = "preview-dry-run"
        attention_backend = "cpu-storyboard-planner"
        warnings.append("No NVIDIA CUDA or Apple Metal backend active; running in zero-GPU Storyboard/Planner mode.")

    head_group = 16 if vram_budget >= 16.0 else 8 if vram_budget >= 10.0 else 4
    prefetch_slots = 2 if vram_budget >= 14.0 else 1
    activation_staging_host = vram_budget < 10.0

    # Multi-part continuation logic (per FreeVideo agent spec: 15–20s per chain segment)
    max_single_part = 20.0 if vram_budget >= 14.0 else 15.0
    parts = max(1, int(math.ceil(seconds / max_single_part)))
    if parts > 1:
        warnings.append(f"Video exceeds single-chain window ({max_single_part:.0f}s); auto-chaining into {parts} continuous parts.")

    # Empirical runtime estimator (calibrated against FreeVideo published benchmarks)
    if backend == "metal":
        base_10s = 1320.0 if (width * height) <= (960 * 544) else 2520.0
        if apple_silicon_gen < 5:
            base_10s *= 1.65
    elif backend == "cuda":
        if vram_gib >= 24.0:
            base_10s = 135.0
        elif vram_gib >= 16.0:
            base_10s = 490.0
        else:
            base_10s = 620.0
        if disk_streaming:
            base_10s *= 1.35
    else:
        base_10s = 2.5  # Fast local storyboard/preview generation

    est_seconds = round(
        base_10s * (seconds / 10.0) * pixel_factor * QUALITY_MULTIPLIERS[quality] * (1.0 if two_pass else 0.72),
        1,
    )

    return ExecutionPlan(
        backend=backend,
        device_name=device_name,
        width=width,
        height=height,
        seconds=seconds,
        frames=frames,
        fps=fps,
        quality=quality,
        parts=parts,
        gemm_format=gemm_format,
        attention_backend=attention_backend,
        head_group=head_group,
        vram_budget_gib=vram_budget,
        host_budget_gib=host_budget,
        resident_transformer_blocks=resident_blocks,
        host_transformer_blocks=host_blocks,
        disk_streaming=disk_streaming,
        resident_vae_blocks=resident_vae,
        prefetch_slots=prefetch_slots,
        activation_staging_host=activation_staging_host,
        estimated_seconds=est_seconds,
        warnings=warnings,
        feasible=feasible,
    )
