
# project-manifests

This repo holds a collection of manifest files in a format that will be read
by the manifest_wiki utility to automatically create web pages in a uniform
format. The web pages are hosted on the oceanai server. The manifest_wiki
utility is also installed on this server. By running manifest_wiki in the
moos-ivp webroot, where this repo is cloned, the pages are all automatically
updated as changes are made.

# File tyes

There are three file types, and the top-level of project manifests contains
these three filetypes for various repos. .mfs, .gfs, loc files:

```bash
$ cd project-manifests
$ ls
blkSAIL_v1.0.mfs          Mission_Systems_v1.2.mfs  moos-ivp-swarm.loc
gobysoft.gfs              mit_seagrant.gfs          moos-ivp-swarm.mfs
gobysoft.mfs              mit_seagrant.mfs          moos-ivp.gfs
Hydroman_Toolbox.gfs      moos-ivp-2680.gfs         moos-ivp.loc
Hydroman_Toolbox.mfs      moos-ivp-2680.loc         moos-ivp.mfs
lamss.gfs                 moos-ivp-2680.mfs         moos.loc
lamss.loc                 moos-ivp-cc.mfs           pavlab.mfs
lamss.mfs                 moos-ivp-other.mfs        README.md
Mission_Systems_v1.2.gfs  moos-ivp-swarm.gfs
```

## Manifest files

A .mfs file, a manifest file, is a text file containing a block of entries
for each app, behavior, or library.

```bash
module   = pHelmIvP
type     = MOOS App
author   = Michael Benjamin
contact  = mikerb@mit.edu, issues@moos-ivp.org
org      = MIT
thumb    = A behavior-based helm with multi-objective optimization based
           (IvP) action selection.
depends  = lib_helmivp, lib_contacts, lib_behaviors-marine,
           lib_behaviors-colregs, lib_behaviors, lib_bhvutil, lib_ivpbuild,
           lib_ivpcore, lib_ivpsolve, lib_geometry, lib_apputil, lib_mbutil,
           lib_logic, lib_genutil, lib_MOOS

group    = MOOS-IvP, Core Autonomy
borndate = 020101
doc_url  = https://oceanai.mit.edu/ivpman/apps/pHelmIvP
license  = GPL
distro   = https://github.com/moos-ivp/moos-ivp/tree/main/ivp/src/pHelmIvP

synopsis = pHelmIvP is a behavior-based autonomous decision-making
  MOOS application. It consists of a set of behaviors reasoning over a
  common decision space such as the vehicle heading and speed.
  Behaviors are reconciled using multi-objective optimization with the
  Interval Programming (IvP) model.  
```

## Group files

A .gfs file, a group file, contains information about on or more groups of manifests.
This grouping will result in a group wiki page creation by manifest_wiki.
It contains the following format, by example for MOOS-IvP:

```bash
//====================================================================
module   = Helm Behaviors
type     = group
author   = Michael Benjamin
contact  = mikerb@mit.edu, issues@moos-ivp.org
org      = MIT

synopsis = The IvP Helm is a behavior based architecture where missions are
  comprised of one or more behaviors influencing the sequence of heading and
  speed decisions (and depth if an underwater vehicle). This group of modules
  comprises the behaviors presently distributed with the IvP Helm. 

distro   = https://github.com/moos-ivp/moos-ivp.git
group    = Helm Behaviors
doc_url  = https://oceanai.mit.edu/ivpman

//===================================================================
module   = MOOS-IvP
type     = group
author   = Michael Benjamin
contact  = mikerb@mit.edu
org      = MIT

synopsis = This group contains all modules in the MOOS-IvP release. All
  MOOS apps, all behaviors, all command line utilities and all libraries.

group    = MOOS-IvP  
doc_url  = https://oceanai.mit.edu/ivpman/
download = git clone https://github.com/moos-ivp/moos-ivp.git
distro   = https://github.com/moos-ivp/moos-ivp.git
```
## Lines of Code Files

A .loc file, a line-of-code file, contains information for several modules,
showing the lines of code, files (files of code, foc), and wkyrs as estimated
by sloccount

```bash
$ cat moos-ivp.loc
...
module=pHelmIvP, loc=3613, foc=9, wkyrs=0.77
module=pHostInfo, loc=624, foc=5, wkyrs=0.12
module=pMapMarkers, loc=411, foc=5, wkyrs=0.08
module=pMarinePIDV22, loc=447, foc=5, wkyrs=0.09
module=pMarineViewer, loc=5009, foc=10, wkyrs=1.09
module=pMissionEval, loc=655, foc=5, wkyrs=0.13
module=pMissionHash, loc=291, foc=5, wkyrs=0.05
module=pNodeReporter, loc=1203, foc=5, wkyrs=0.24
module=pObstacleMgr, loc=1114, foc=5, wkyrs=0.22
...
```

# Futher information

Adding your manifests is done by (a) creating one or more sets of .mfs, .gfs, .loc
files for one or more repos (b) add it to this repo directly if you have write
permission, or submit a PR. Once it has been added/accepted, it will soon appear
on the MOOS-IvP website pending approval of the moderators of this repo.

Important further guidance: https://oceanai.mit.edu/moos-ivp/manifests-howto

**[Browse the interactive dependency graph →](https://pavlab-mit.github.io/project-manifests/)**