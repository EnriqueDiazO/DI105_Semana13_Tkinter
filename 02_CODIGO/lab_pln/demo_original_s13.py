import torch
from torch import nn


class AttentionBlock(nn.Module):
    """Multi-head self-attention block with residual normalization."""

    def __init__(self, embed_dim: int = 8, num_heads: int = 2) -> None:
        super().__init__()
        self.attention = nn.MultiheadAttention(embed_dim, num_heads, batch_first=True)
        self.norm = nn.LayerNorm(embed_dim)

    def forward(self, tokens: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        attended, weights = self.attention(tokens, tokens, tokens, need_weights=True)
        return self.norm(tokens + attended), weights


class MiniTransformer(nn.Module):
    """Minimal Transformer-style classifier for token ids."""

    def __init__(self, vocab_size: int = 12, embed_dim: int = 8, num_classes: int = 2) -> None:
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embed_dim)
        self.block = AttentionBlock(embed_dim=embed_dim)
        self.classifier = nn.Linear(embed_dim, num_classes)

    def forward(self, token_ids: torch.Tensor) -> torch.Tensor:
        tokens = self.embedding(token_ids)
        encoded, _ = self.block(tokens)
        pooled = encoded.mean(dim=1)
        return self.classifier(pooled)
