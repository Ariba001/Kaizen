#!/bin/bash
# Builds the website demo and puts it on the gh-pages branch, which GitHub shows
# at https://ariba001.github.io/Kaizen/. That branch only ever holds built files.
set -e
cd "$(dirname "$0")/.."
name="$(git config user.name)" email="$(git config user.email)" to="$(git remote get-url origin)"
/usr/bin/python3 demo/build.py
cd site
git init --quiet --initial-branch gh-pages
git add --all
git -c user.name="$name" -c user.email="$email" commit --quiet --message "Build the website demo"
git push --force "$to" gh-pages
rm -rf .git
