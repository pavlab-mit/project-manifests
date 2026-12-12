#!/usr/bin/env python3
"""Build the interactive manifest graph page.

Reads every .mfs (module manifests), .gfs (group descriptions) and .loc
(lines-of-code) file in the repository root and writes a single
self-contained HTML page with the graph data embedded.

Usage:
    python3 graph/build_graph.py [--root .] [--out _site/index.html]

Only the Python standard library is used, so it runs anywhere (including
a bare GitHub Actions runner) with no installs.
"""
import argparse
import collections
import datetime
import glob
import json
import os
import re
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
KEY_RE = re.compile(r"^([A-Za-z_]+)\s*=\s*(.*)$")


def parse_blocks(path):
    """Parse a .mfs/.gfs file into a list of dicts, one per module block.

    Blocks are separated by '//' comment lines or by a new 'module =' line.
    A line that starts with whitespace continues the previous key's value.
    """
    blocks, cur, key = [], {}, None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for raw in fh:
            line = raw.rstrip("\n").rstrip("\r")
            s = line.strip()
            if s.startswith("//"):
                if cur:
                    blocks.append(cur)
                cur, key = {}, None
                continue
            m = KEY_RE.match(line)
            if m and not line[:1].isspace():
                key, val = m.group(1).lower(), m.group(2).strip()
                if key == "module" and "module" in cur:
                    blocks.append(cur)
                    cur = {}
                cur[key] = (cur[key] + " " + val).strip() if key in cur else val
            elif s and key:
                cur[key] = (cur[key] + " " + s).strip()
    if cur:
        blocks.append(cur)
    return [b for b in blocks if b.get("module")]


def parse_loc(path):
    out = {}
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            d = {}
            for kv in line.strip().split(","):
                if "=" in kv:
                    k, v = kv.split("=", 1)
                    d[k.strip()] = v.strip()
            name = d.pop("module", None)
            if not name:
                continue
            rec = {}
            for k in ("loc", "foc", "wkyrs"):
                try:
                    rec[k] = float(d[k]) if k == "wkyrs" else int(float(d[k]))
                except (KeyError, ValueError):
                    pass
            out[name] = rec
    return out


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------
TYPE_MAP = {
    "moos app": "MOOS App", "moosapp": "MOOS App", "gobymoosapp": "MOOS App",
    "goby-moos app": "MOOS App",
    "behavior": "Behavior", "behaviour": "Behavior",
    "library": "Library",
    "command line utility": "Command-line utility",
    "gui utility": "GUI tool", "graphical engineering tool": "GUI tool",
}


def norm_type(t):
    return TYPE_MAP.get((t or "").strip().lower(), "Other tool")


# Short names used in some manifests for modules that do have a manifest.
DEP_ALIASES = {
    "geometry": "lib_geometry", "mbutil": "lib_mbutil", "apputil": "lib_apputil",
    "contacts": "lib_contacts", "swimmers": "lib_swimmers",
    "marineview": "lib_marineview", "libmoos": "lib_MOOS",
    "ivp_behaviors": "lib_behaviors",
    "goby/moos": "libgoby_moos", "goby/util": "libgoby", "goby/time": "libgoby",
    "goby_time": "libgoby", "goby/acomms": "libgoby", "goby/protobuf": "libgoby",
}
# Spelling variants of third-party / unmanifested dependencies.
EXT_ALIASES = {
    "boost": "Boost", "opencv": "OpenCV", "fltk": "FLTK", "lib_fltk": "FLTK",
    "lib_fltk_gl": "FLTK", "tiff": "libtiff", "lib_tiff": "libtiff",
    "moosgeodesy": "lib_MOOSGeodesy", "lib_moosgeodesy": "lib_MOOSGeodesy",
    "lib_genpoly": "lib_gen_poly", "nvidia optix": "NVIDIA OptiX",
    "nvidia cub": "NVIDIA CUB", "cuda": "CUDA", "pcl": "PCL",
    "px4 software": "PX4", "savedepth.hpp (from zed sdk)": "ZED SDK",
    "json for modern c++": "JSON for Modern C++", "lib_anrfp_util": "lib_anrp_util",
    "dccl/protobuf": "DCCL", "protobuf": "protobuf", "proj": "PROJ",
}
# Language-standard requirements are not dependencies.
DROP_RE = re.compile(r"^c\+\+\d+(\s+(required|optional))?$", re.I)
VERSION_RE = re.compile(r"\s+v?\d+(\.\d+)*$")


def split_list(s):
    return [t.strip() for t in re.split(r",", s or "") if t.strip()]


def canon_dep(tok, known):
    """Return (node_id, kind) or None. kind is 'module' or 'external'."""
    t = VERSION_RE.sub("", tok.strip())
    if not t or DROP_RE.match(t):
        return None
    if t in known:
        return t, "module"
    low = t.lower()
    if low in DEP_ALIASES and DEP_ALIASES[low] in known:
        return DEP_ALIASES[low], "module"
    for k in known:  # case-insensitive exact match on a manifested module
        if k.lower() == low:
            return k, "module"
    name = EXT_ALIASES.get(low, t)
    return name, "external"


GROUP_ALIASES = {"vizualization": "visualization", "virtualocean": "virtualocean"}


def norm_key(s):
    k = re.sub(r"[^a-z0-9]", "", s.lower())
    return GROUP_ALIASES.get(k, k)



def parse_born(s):
    s = (s or "").strip()
    if re.fullmatch(r"\d{6}", s):
        yy = int(s[:2])
        return "%d-%s" % (2000 + yy if yy < 70 else 1900 + yy, s[2:4])
    return None


def safe_url(u):
    u = (u or "").strip()
    if re.match(r"^https?://", u, re.I):
        return u
    if re.match(r"^(github\.com|gitlab\.com|oceanai\.mit\.edu|moos-ivp\.org)", u, re.I):
        return "https://" + u
    return None


# ---------------------------------------------------------------------------
# Build
# ---------------------------------------------------------------------------
def build(root):
    raw_mods = []
    for f in sorted(glob.glob(os.path.join(root, "*.mfs"))):
        repo = os.path.basename(f)[:-4]
        for b in parse_blocks(f):
            b["_repo"] = repo
            raw_mods.append(b)

    group_info = {}

    def add_group(b, repo):
        g = group_info.setdefault(norm_key(b["module"]), {
            "name": b["module"], "repos": [], "synopsis": "",
            "doc_url": None, "distro": None, "author": "", "org": "", "tlo_ref": ""})
        if repo not in g["repos"]:
            g["repos"].append(repo)
        for k in ("synopsis", "author", "org"):
            if not g[k] and b.get(k):
                g[k] = b[k]
        g["doc_url"] = g["doc_url"] or safe_url(b.get("doc_url"))
        g["distro"] = g["distro"] or safe_url(b.get("distro"))
        # Optional MIT Technology Licensing Office reference. Field names are
        # read case-insensitively, so tlo_ref, TLO_REF and Tlo_Ref all work.
        if not g["tlo_ref"] and (b.get("tlo_ref") or "").strip():
            g["tlo_ref"] = b["tlo_ref"].strip()
        # A group block's own 'group =' line names the tag(s) modules use for it.
        # When it lists several tags, the one contained in the group's own
        # name is its identity (e.g. "Hydroman" for "Hydroman_Toolbox").
        tags = split_list(b.get("group", ""))
        own = norm_key(b["module"])
        hits = [t for t in tags if norm_key(t) and norm_key(t) in own]
        tag = hits[0] if hits else (tags[0] if len(tags) == 1 else None)
        if tag:
            group_info.setdefault(norm_key(tag), g)

    for f in sorted(glob.glob(os.path.join(root, "*.gfs"))):
        for b in parse_blocks(f):
            add_group(b, os.path.basename(f)[:-4])
    # Some .mfs files also carry a 'type = group' block.
    for b in [b for b in raw_mods if (b.get("type") or "").strip().lower() == "group"]:
        add_group(b, b["_repo"])
    raw_mods = [b for b in raw_mods if (b.get("type") or "").strip().lower() != "group"]

    loc_by_file, loc_all = {}, {}
    for f in sorted(glob.glob(os.path.join(root, "*.loc"))):
        d = parse_loc(f)
        loc_by_file[os.path.basename(f)[:-4]] = d
        for k, v in d.items():
            loc_all.setdefault(k, v)

    # De-duplicate: the same module listed twice in one file is merged;
    # the same name in two different files keeps the first, noting the other.
    mods, seen = [], {}
    for b in raw_mods:
        name = b["module"].strip()
        if name in seen:
            other = seen[name]
            if b["_repo"] != other["repo"] and b["_repo"] not in other["also_in"]:
                other["also_in"].append(b["_repo"])
            continue
        node = {
            "id": name, "kind": "module", "repo": b["_repo"], "also_in": [],
            "type": norm_type(b.get("type")), "type_raw": b.get("type", ""),
            "thumb": b.get("thumb", ""), "synopsis": b.get("synopsis", ""),
            "author": b.get("author", ""), "contact": b.get("contact", ""),
            "org": b.get("org", ""), "license": b.get("license", ""),
            "born": parse_born(b.get("borndate")),
            "doc_url": safe_url(b.get("doc_url")),
            "distro": safe_url(b.get("distro")),
            "download": b.get("download", ""),
            "_depends": b.get("depends", ""), "_group": b.get("group", ""),
        }
        lf = loc_by_file.get(b["_repo"], {})
        for cand in (name, "app_" + name, "lib_" + name):
            rec = lf.get(cand) or loc_all.get(cand)
            if rec:
                node.update(rec)
                break
        seen[name] = node
        mods.append(node)

    known = set(seen)
    externals = {}
    links = set()
    tag_names = {}  # first spelling seen for groups with no .gfs entry
    for n in mods:
        for tok in split_list(n.pop("_depends")):
            r = canon_dep(tok, known)
            if not r:
                continue
            target, kind = r
            if target == n["id"]:
                continue
            if kind == "external":
                ext = externals.setdefault(target, {
                    "id": target, "kind": "external",
                    "type": "Unmanifested library" if target.startswith("lib") else "External dependency",
                    "repo": "", "spellings": []})
                if tok not in ext["spellings"]:
                    ext["spellings"].append(tok)
            links.add((n["id"], target))

        groups = []
        for g in split_list(n.pop("_group")):
            info = group_info.get(norm_key(g))
            gname = info["name"] if info else tag_names.setdefault(norm_key(g), g)
            if gname not in groups:
                groups.append(gname)
        n["groups"] = groups

    group_members = collections.defaultdict(list)
    for n in mods:
        for g in n["groups"]:
            group_members[g].append(n["id"])
    groups_out = []
    for gname, members in sorted(group_members.items(), key=lambda kv: kv[0].lower()):
        info = group_info.get(norm_key(gname), {})
        groups_out.append({
            "name": gname, "members": sorted(members, key=str.lower),
            "synopsis": info.get("synopsis", ""), "doc_url": info.get("doc_url"),
            "distro": info.get("distro"), "repos": info.get("repos", []),
            "tlo_ref": info.get("tlo_ref") or None,
        })
    # A group with a TLO reference is listed even before any module is tagged with it.
    listed = {norm_key(g["name"]) for g in groups_out}
    for info in {id(v): v for v in group_info.values()}.values():
        if info.get("tlo_ref") and norm_key(info["name"]) not in listed:
            listed.add(norm_key(info["name"]))
            groups_out.append({
                "name": info["name"], "members": [], "synopsis": info.get("synopsis", ""),
                "doc_url": info.get("doc_url"), "distro": info.get("distro"),
                "repos": info.get("repos", []), "tlo_ref": info["tlo_ref"],
            })
    groups_out.sort(key=lambda g: g["name"].lower())

    nodes = mods + sorted(externals.values(), key=lambda e: e["id"].lower())
    for n in nodes:
        for k in [k for k, v in n.items() if v in ("", None, [])]:
            del n[k]

    repos = sorted({n["repo"] for n in mods}, key=str.lower)
    return {
        "nodes": nodes,
        "links": [{"source": s, "target": t} for s, t in sorted(links)],
        "groups": groups_out,
        "repos": repos,
    }


def git_meta(root):
    try:
        sha = subprocess.check_output(["git", "-C", root, "rev-parse", "--short", "HEAD"],
                                      stderr=subprocess.DEVNULL, text=True).strip()
        when = subprocess.check_output(["git", "-C", root, "log", "-1", "--format=%cs"],
                                       stderr=subprocess.DEVNULL, text=True).strip()
        return sha, when
    except Exception:
        return None, datetime.date.today().isoformat()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=os.path.dirname(HERE),
                    help="folder holding the .mfs/.gfs/.loc files (default: repo root)")
    ap.add_argument("--template", default=os.path.join(HERE, "template.html"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(HERE), "_site", "index.html"))
    ap.add_argument("--json", help="also write the graph data as JSON to this path")
    args = ap.parse_args()

    data = build(args.root)
    sha, when = git_meta(args.root)
    data["meta"] = {"commit": sha, "date": when}

    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    blob = blob.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    with open(args.template, encoding="utf-8") as fh:
        html = fh.read()
    html = html.replace("/*__GRAPH_DATA__*/null", blob)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(html)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)

    mods = sum(1 for n in data["nodes"] if n["kind"] == "module")
    print("Wrote %s: %d modules, %d external deps, %d links, %d groups"
          % (args.out, mods, len(data["nodes"]) - mods, len(data["links"]), len(data["groups"])))


if __name__ == "__main__":
    main()
