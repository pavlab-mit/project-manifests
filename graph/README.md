# Manifest dependency graph

An interactive, searchable graph of every module described in this repo's
manifests, published with GitHub Pages:

**https://pavlab-mit.github.io/project-manifests/**

The page has three views, switched at the top right: **Module Graph**,
**Group Graph** and **List**. Visitors can:

- **Explore dependencies.** Click a module to see what it depends on and what
  depends on it. Turn on *Highlight indirect dependencies too* to follow the
  whole chain.
- **Search and filter.** Search by module name, author, repo or summary.
  Filter by module type or repository.
- **Read module details.** The side panel shows the synopsis, author, license,
  lines of code, documentation and source links, and groups.
- **Browse by group.** Pick a group (Core Autonomy, ALog Toolbox, …) to
  highlight its members and read the group description, or show only that
  group.
- **See how groups connect.** The *Group Graph* shows only the groups. A
  line joins two groups when a module in one depends on a module in the other,
  and thicker lines mean more such links. Click a group to see which groups it
  connects to, or click a line to list the module dependencies behind it. You
  can hide weak connections, tags without a description, or groups with no
  connections.
- **Use a table instead.** The *List* view shows the same data as a sortable
  table.

## Linking to a module or group

- `https://pavlab-mit.github.io/project-manifests/#pHelmIvP`
- `https://pavlab-mit.github.io/project-manifests/#group=Core%20Autonomy`
- `https://pavlab-mit.github.io/project-manifests/#group-graph` (opens the Group Graph)

## How it's built

`build_graph.py` reads every `*.mfs`, `*.gfs` and `*.loc` file in the repo
root. It uses only the Python standard library. It embeds the result into
`template.html` and writes one self-contained `_site/index.html`. The
`.github/workflows/manifest-graph.yml` workflow runs it on every push to
`main` and deploys the page, so a new or edited manifest shows up within a
minute or two.

To build it locally:

```bash
python3 graph/build_graph.py            # writes _site/index.html
open _site/index.html                   # or xdg-open on Linux
```

### How the data is read

| Manifest field | Used for |
|---|---|
| `module` | Node name |
| `type` | Node shape and colour. Spellings are grouped, so `MOOSApp`, `GobyMOOSApp` and `Goby-MOOS App` all count as MOOS App. |
| `depends` | Arrows. Names that match another manifest link to it, and short forms like `geometry` or `goby/moos` are resolved. Anything else becomes a third-party or unmanifested-library node. Version numbers such as `PCL 1.8.0` are dropped. |
| `group` | Group membership. Descriptions come from `.gfs` files, or from a `type = group` block in an `.mfs`. |
| `.loc` entries | Lines of code, files and work-years, matched on `name`, `app_name` or `lib_name` |

If a dependency shows up as an unmanifested library when it really is one of
the modules here, either use the exact module name in `depends`, or add the
alias to `DEP_ALIASES` in `build_graph.py`.

## One-time setup

In the GitHub repo, go to **Settings → Pages → Build and deployment → Source**
and choose **GitHub Actions**.
