"""JaCoCo XML 覆盖率解析 — 语句覆盖率（LINE）+ 分支覆盖率（BRANCH）"""
import xml.etree.ElementTree as ET
import sys


def parse_coverage(xml_path: str) -> dict:
    """解析 JaCoCo Cobertura-format XML，返回覆盖率 dict。

    返回:
        {
            "line_coverage": float,    # 语句覆盖率 (covered / total)
            "branch_coverage": float,  # 分支覆盖率
            "results": [str, ...],     # 每文件详情（打印用）
            "avg_line": float,
            "avg_branch": float,
        }
    """
    tree = ET.parse(xml_path)
    root = tree.getroot()
    line_coverages = []
    branch_coverages = []
    results = []

    for sourcefile in root.findall('.//sourcefile'):
        name = sourcefile.attrib['name']
        line_missed = line_covered = branch_missed = branch_covered = None

        for counter in sourcefile.findall('counter'):
            ctype = counter.attrib['type']
            missed = int(counter.attrib['missed'])
            covered = int(counter.attrib['covered'])
            if ctype == 'LINE':
                line_missed = missed
                line_covered = covered
            elif ctype == 'BRANCH':
                branch_missed = missed
                branch_covered = covered

        if line_covered is not None and line_missed is not None:
            total = line_missed + line_covered
            line_cov = line_covered / total if total > 0 else 0
            line_coverages.append(line_cov)
            line_cov_str = f"{line_cov * 100:.2f}%"

            if branch_covered is not None and branch_missed is not None:
                total_b = branch_missed + branch_covered
                branch_cov = branch_covered / total_b if total_b > 0 else 0
                branch_coverages.append(branch_cov)
                branch_cov_str = f"{branch_cov * 100:.2f}%"
            else:
                branch_cov_str = "无分支"

            results.append(f"name:{name},line coverage:{line_cov_str},branch coverage:{branch_cov_str}")
        else:
            results.append(f"name:{name},编译失败")

    avg_line = (sum(line_coverages) / len(line_coverages) * 100) if line_coverages else 0
    avg_branch = (sum(branch_coverages) / len(branch_coverages) * 100) if branch_coverages else 0

    results.append(f"所有文件平均行覆盖率: {avg_line:.2f}%")
    results.append(f"所有文件平均分支覆盖率: {avg_branch:.2f}%")

    return {
        "line_coverage": round(avg_line / 100, 4),
        "branch_coverage": round(avg_branch / 100, 4),
        "results": results,
        "avg_line": round(avg_line, 2),
        "avg_branch": round(avg_branch, 2),
    }


if __name__ == "__main__":
    if len(sys.argv) > 1:
        path = sys.argv[1]
    else:
        path = input("coverage.xml 路径: ").strip()
        if not path:
            path = "宇翔哥/no_method.xml"
    r = parse_coverage(path)
    for line in r["results"]:
        print(line)
