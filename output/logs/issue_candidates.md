# 第三题（1）从现象检索历史 Issue

- 生成时间：2026-12-24 20:12:35
- 查询词：`git status shows modified files, git diff empty, git add nothing to commit, phantom modification, .gitattributes text=auto eol=lf, Windows, CRLF`
- 工具：find_cases(query) -> 5 条候选；get_issue(issue_number) -> 详情（find_cases 耗时 48.1 ms）

## 前五个不同候选（find_cases 原始返回）

| 排名 | Issue | 标题 | 位置 | 距离 | 报告版本 | 状态 | 评论/附回复 |
|---|---|---|---|---|---|---|---|
| 1 | [#6410](https://github.com/git-for-windows/git/issues/6410) | `git status` reports phantom modifications for files under line-ending conversion because the size fast-path skips the clean filter — please re-evaluate this trade-off | git-for-windows/git / Issue #6410 / 报告正文 | 0.1256 | 2.42.0.windows.2 | open | 2/2 |
| 2 | [#1199](https://github.com/git-for-windows/git/issues/1199) | git difftool: 'warning: both files modified' for executable (mode 755) files on mounted linux share | git-for-windows/git / Issue #1199 / 报告正文 | 0.1453 | 2.13.0.windows.1 | closed | 2/0 |
| 3 | [#1437](https://github.com/git-for-windows/git/issues/1437) | `git status` reports (non-existent) modifications after `git stash push` | git-for-windows/git / Issue #1437 / 报告正文 | 0.1464 | 2.16.0.windows.2 | closed | 4/0 |
| 4 | [#939](https://github.com/git-for-windows/git/issues/939) | Git status says that there are no changes after file rename | git-for-windows/git / Issue #939 / 报告正文 | 0.1507 | 2.10.1.windows.1 | closed | 4/0 |
| 5 | [#2344](https://github.com/git-for-windows/git/issues/2344) | Git does not notice my modified files | git-for-windows/git / Issue #2344 / 报告正文 | 0.1525 | 2.23.0.windows.1 | closed | 6/0 |

## 最相关 Issue：#6410

- 标题：`git status` reports phantom modifications for files under line-ending conversion because the size fast-path skips the clean filter — please re-evaluate this trade-off
- 链接：https://github.com/git-for-windows/git/issues/6410
- 位置：git-for-windows/git / Issue #6410 / 报告正文
- 报告版本：2.42.0.windows.2；报告系统：Windows 11 Pro (10.0.26200
- 状态：open；创建：2026-09-13；评论：2；快照：2026-12-12

### 正文摘录（get_issue 返回的 excerpt）

```text
- Git version: reproduced on git version 2.42.0.windows.2; the behavior is by design in read-cache.c and present in all current versions.
- OS: Windows 11 Pro (10.0.26200), but the defect is in cross-platform core behavior — it affects any platform whenever a clean/smudge or EOL conversion is active (git-lfs users on Linux hit the same thing).
- Options: repository uses .gitattributes with * text=auto eol=lf; no relevant non-default config.
### Minimal reproduction

git init t && cd t
printf '* text eol=lf\n' > .gitattributes
printf 'one\ntwo\nthree\n' > file.txt
git add . && git commit -m init
# A tool (javadoc, code generators, many Windows editors) rewrites the file
# with CRLF but IDENTICAL content:
sed -i 's/$/\r/' file.txt
git status --short # -> M file.txt
git diff # -> empty; content is identical after the clean filter
git add file.txt # -> stages nothing (clean filter finds content identical)
git status --short # -> clean again, file still CRLF on disk
### What happens and why
```

### 维护者 / 后续回复（notes）

**回复 1** — tboegi，2026-09-15，https://github.com/git-for-windows/git/issues/6410#issuecomment-5676544683

```text
@Curtis-Allen-Smith Thanks for a well-written report.
A reproduction receipt and a in-deep analyzes.
(Out of interest: Did some ai-tool help here ?)
Please allow some comments:
a) This is a generic Git-problem, flaw, bug, not-yet-implemented-feature,
 however we call it. It should be reported to the Git mailing list, I think.
 Feel free do so, otherwise I can help in a couple o
```

**回复 2** — hPKt3285，2026-11-09，https://github.com/git-for-windows/git/issues/6410#issuecomment-6733797491

```text
Adding an independent reproduction on a different version and OS, in case it helps.
Environment:
- git version 2.47.1.windows.1
- Windows 10 22H2 (10.0.19045)
- repository-local core.autocrlf=false; the only relevant configuration is .gitattributes with * text eol=lf
Commands (PowerShell 5.1, file written through .NET so the bytes are exact):
git init t
cd t
git config core.aut
```

