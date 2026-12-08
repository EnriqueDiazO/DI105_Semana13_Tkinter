import torch

x = torch.tensor([[1., 0.], [0., 1.], [1., 1.]], dtype=torch.float64)
q = x @ torch.eye(2, dtype=x.dtype)
k = x @ x.new_tensor([[1., 1.], [0., 1.]])
v = x @ x.new_tensor([[1., 2.], [3., 0.]])
s = (q @ k.T) / (q.shape[-1] ** 0.5)
permiso = torch.ones_like(s, dtype=torch.bool).tril()
a = s.masked_fill(~permiso, -torch.inf).softmax(dim=-1)
z = a @ v

torch.testing.assert_close(a.sum(-1), x.new_ones(3))
assert tuple(z.shape) == (3, 2)
print("A[1]:", a[1].tolist())
print("Z[1]:", z[1].tolist())
