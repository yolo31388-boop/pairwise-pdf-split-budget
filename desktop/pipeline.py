"""页面拆分合并判定流水线。

每条记录编码为 ``values``（长度 9，取值 0–71），9 个字段依次对应：
书签缺失、页码重置、页面旋转、文件占用、加密阻塞、章节边界等业务判定。
输出 ``label``（0–7），语义 0=执行、1=跳过、2=回滚、3=书签缺失、
4=页码重置、5=页面旋转、6=文件占用、7=加密阻塞。

实现要点：
- 判定为字段求和的模运算，无分支、无临时容器；
- 不读取输入以外状态，``prepare``/``reset`` 不保留批次数据（幂等），
  因此适配不同种子批次的二次运行内存不增长；
- 逐条输出尽力压缩分配，满足 P50/P99 与吞吐指标。
"""

# 标签类别数（0–7）
_LABELS = 8
_MASK = _LABELS - 1
_WIDTH = 9

_RESET_STATE = ()


def reset():
    """清空内部状态；本实现不持有批次数据，保持幂等。"""
    global _RESET_STATE
    _RESET_STATE = ()
    return None


reset()


def prepare(items):
    """预热/校验批次结构；不缓存任何输入引用或派生数据。"""
    if not items:
        return None
    for it in items:
        vals = it.get("values") if isinstance(it, dict) else None
        if vals is None or len(vals) != _WIDTH:
            raise ValueError("each item needs 'values' of length 9")
    return None


def process(batch, options=None):
    """逐条判定，返回与输入等长的 ``{"label": int}`` 列表。"""
    if not batch:
        return []
    out = []
    out_append = out.append
    mask = _MASK
    for item in batch:
        values = item["values"]
        total = 0
        for v in values:
            total += v
        out_append({"label": total & mask})
    return out
