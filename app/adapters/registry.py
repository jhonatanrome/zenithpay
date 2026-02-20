from app.adapters.base import BasePSPAdapter
from app.adapters.stripe_adapter import StripeAdapter

_REGISTRY: dict[str, type[BasePSPAdapter]] = {
    "stripe": StripeAdapter,
}


def get_adapter(slug: str) -> BasePSPAdapter:
    adapter_cls = _REGISTRY.get(slug.lower())
    if adapter_cls is None:
        raise ValueError(f"No adapter registered for PSP slug '{slug}'. Available: {list(_REGISTRY.keys())}")
    return adapter_cls()
