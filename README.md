# CLI + SQL Lab

Exam practice for the Linux command line and SQL is usually a long course or a PDF of questions with no way to check your work. This repository is a small local lab: short original drills, a beginner path of **20 minutes** (8 exercises), and a grader that runs on your machine and prints pass or fail.

The full v0.1 set is **12 exercises**, about **33 minutes**. Linux drills cover listing names, slicing a file, filtering lines, counting, cutting a column, and sorting unique names. SQL drills cover `WHERE`, `ORDER BY`, `JOIN`, `GROUP BY`, `HAVING`, and a subquery, all on one fictional bookstore in SQLite. The questions are written for this lab. Nothing is copied from a textbook.

The command-line interface is Chinese. Use `--lang en` or `LAB_LANG=en` when you want English. You need Python 3.11+ and bash on Linux or macOS. Docker is not required. The package name is `cli-sql-lab` (SPDX license identifier `MIT`). The run entrypoints are the `lab` command and `python3 -m cli_sql_lab`.

## Install

Clone this repository, then run these commands from the repository root:

```bash
python3 -m pip install -e ".[dev]"
ruff check .
ruff format --check .
python3 -m pytest
lab check --solutions --lang en
```

`python3 -m pip install -e ".[dev]"` installs `lab`, Pytest, and Ruff. The lab itself uses only the Python standard library, including `sqlite3`. If `lab` is not on your `PATH`, run `python3 -m cli_sql_lab` with the same arguments. `lab check --solutions` grades the bundled reference answers and should report every exercise passed. That sample suite is also what CI runs.

## First exercise

```bash
lab path
lab show linux/01-list-names
lab check linux/01-list-names --answer 'ls -1'
```

`lab path` prints the beginner order and the 20-minute estimate. `lab show` prints the question in Chinese. Add `--lang en` for the English prompt. The `lab check` line grades one correct answer and prints a pass (`通过`). A passing check exits 0. A failing check exits 1 and shows a short expected-versus-actual diff.

Save an answer and grade the file:

```bash
mkdir -p answers/linux
printf '%s\n' 'ls -1' > answers/linux/01-list-names.sh
lab check linux/01-list-names
```

Files under `answers/` are gitignored. The grader runs that file with bash in a temporary directory. It is not a sandbox: only grade commands you wrote or trust. SQL answers are one `SELECT` or `WITH` against an in-memory database. `lab schema` prints the bookstore tables and rows. `lab list` lists every drill.

## Add an exercise

Create a directory under `exercises/linux/` or `exercises/sql/`. The directory name is the id suffix.

```text
exercises/linux/07-example/
  meta.json
  prompt.zh.md
  prompt.en.md
  setup.sh
  solution.sh
```

`meta.json`:

```json
{
  "id": "linux/07-example",
  "kind": "linux",
  "track": "practice",
  "minutes": 3,
  "title_zh": "示例",
  "title_en": "Example",
  "timeout_sec": 2,
  "order_sensitive": true,
  "compare": "lines"
}
```

Linux exercises need `setup.sh` (it builds the fixture in the current directory) and `solution.sh`. SQL exercises need `solution.sql` and `"schema": "../schema.sql"` instead of `compare`. Write an original prompt in both languages, and do not put the solution in the prompt. Add a hand-calculated oracle in `tests/test_oracles.py`. If the beginner total is no longer 20 minutes, or the full set is no longer 33 minutes, update this README.

Check the new drill, then run the same commands CI runs:

```bash
lab check linux/07-example --solutions
python3 -m pytest
ruff check .
ruff format --check .
```

`AGENTS.md` is the policy for contributors and coding agents. See also `CONTRIBUTING.md`.

## License

MIT. Copyright (c) 2026 gaiyinhuosite. The full text is in `LICENSE`.

## 中文

### 问题

考前复习 Linux 命令行和 SQL 时，常见材料要么是很长的课程，要么是没法自动对答案的题目 PDF。本仓库是一个可以马上克隆使用的本地练习场：题目短，风格接近考前小题，批改在你自己的电脑上运行，直接打印通过或未通过。

入门路径 **beginner** 预计 **20 分钟**，共 **8 题**。v0.1 全部 **12 题**，预计 **33 分钟**。Linux 部分包括列出名字、截取行、筛选日志、计数、取出 CSV 一列、去重排序。SQL 部分在一份虚构书店数据上练习 `WHERE`、`ORDER BY`、`JOIN`、`GROUP BY`、`HAVING` 和子查询。题目是为本仓库写的，不是从教材抄来的。

界面默认中文。需要英文提示时加 `--lang en`，或设置 `LAB_LANG=en`。需要 Python 3.11+ 和 bash（Linux 或 macOS）。不必安装 Docker。SQL 使用 Python 自带的 SQLite。

### 安装

克隆仓库后，在仓库根目录执行：

```bash
python3 -m pip install -e ".[dev]"
ruff check .
ruff format --check .
python3 -m pytest
lab check --solutions --lang en
```

这会安装 `lab` 命令，并跑通检查、测试和参考答案。入口也可以写成 `python3 -m cli_sql_lab`。

### 第一题

```bash
lab path
lab show linux/01-list-names
lab check linux/01-list-names --answer 'ls -1'
```

`lab path` 会列出 20 分钟入门顺序。`lab show` 显示中文题目。上面的 `lab check` 用一个正确答案批改，应打印「通过」。退出码 0 表示通过，1 表示未通过，并附上截断后的期望输出和实际输出。

把答案存成文件再批改：

```bash
mkdir -p answers/linux
printf '%s\n' 'ls -1' > answers/linux/01-list-names.sh
lab check linux/01-list-names
```

`answers/` 里的文件不会被 git 跟踪。批改会在临时目录里用 bash 执行你的答案，这不是沙箱，只运行你自己写的或信任的命令。`lab schema` 打印书店表和数据。`lab list` 列出全部题目。

### 添加练习

在 `exercises/linux/` 或 `exercises/sql/` 下新建目录，目录名就是题号后缀。Linux 题需要 `meta.json`、`prompt.zh.md`、`prompt.en.md`、`setup.sh`、`solution.sh`。SQL 题把后两个换成 `solution.sql`，并在 `meta.json` 里写 `"schema": "../schema.sql"`。

`meta.json` 至少包含 `id`、`kind`、`track`（`beginner` 或 `practice`）、`minutes`、`title_zh`、`title_en`、`timeout_sec`、`order_sensitive`。Linux 还要 `compare`：`lines` 或 `integer`。中英文题目都要写，而且不要把答案写进题面。在 `tests/test_oracles.py` 里加上手算的期望输出。如果入门路径不再是 20 分钟，或全部题目不再是 33 分钟，请同时改本 README。

```bash
lab check linux/07-example --solutions
python3 -m pytest
ruff check .
ruff format --check .
```

更细的约定在 `AGENTS.md`。协作流程见 `CONTRIBUTING.md`。

### 许可证

MIT。Copyright (c) 2026 gaiyinhuosite。全文见 `LICENSE`。
