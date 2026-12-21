from __future__ import annotations


def simulate_toilet_visit(pressure_score: int = 50) -> dict:
    score = max(0, min(100, int(pressure_score)))
    stages = ["进入厕所", "整理上下文", "排出冗余", "冲水完成"]
    return {"simulated": True, "pressure_score": score, "stages": stages,
            "status": "畅通" if score < 40 else "轻度堵塞" if score < 70 else "严重便秘",
            "message": "模拟流程完成；没有清理任何真实文件。"}


def hold_it_mode(pressure_score: int = 50) -> dict:
    score = max(0, min(100, int(pressure_score)))
    return {"simulated": True, "pressure_score": score,
            "status": "舒适" if score < 40 else "不太妙" if score < 75 else "临界警告",
            "message": "这是娱乐模拟，不代表真实上下文或磁盘状态。"}


def health_score(used_bytes: int, threshold_bytes: int, stale_file_count: int = 0) -> dict:
    if min(used_bytes, threshold_bytes, stale_file_count) < 0 or threshold_bytes == 0:
        raise ValueError("用量和文件数不能为负，阈值必须大于零")
    ratio = used_bytes / threshold_bytes
    score = max(0, min(100, round(100 - max(0, ratio - 0.5) * 80 - stale_file_count * 2)))
    return {"score": score, "label": "通畅" if score >= 80 else "轻度堵塞" if score >= 55 else "严重便秘",
            "source": "filesystem_metrics", "simulated": False}
