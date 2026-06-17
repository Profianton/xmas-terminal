# -------------------------
# Config
# -------------------------
TEMPLATE_OWNER="Profianton"
TEMPLATE_REPO="template"
# -------------------------
# 1. Fetch remote branches dynamically
# -------------------------
echo "Fetching templates..."

branches=$(
  gh api "repos/$TEMPLATE_OWNER/$TEMPLATE_REPO/branches" \
    --jq '.[].name'
)
if [ -z "$branches" ]; then
  echo "Failed to fetch branches from template repo."
  exit 1
fi

# -------------------------
# 2. Select template via fzf (arrow-key UI)
# -------------------------
template=$(echo "$branches" | $(nix-shell -p fzf --run 'which fzf') --height 40% --border --prompt="Select template branch: ")

if [ -z "$template" ]; then
  echo "No template selected. Aborting."
  return 1
fi

# -------------------------
# 4. Get default branch name from git config
# -------------------------
default_branch=$(git config --global init.defaultBranch)
default_branch=${default_branch:-main}

echo "Using branch name: $default_branch"

# -------------------------
# 5. Clone selected branch
# -------------------------
echo "Cloning branch '$template'..."
gh repo clone "$TEMPLATE_OWNER/$TEMPLATE_REPO" . -- --branch "$template" --single-branch


# -------------------------
# 6. update git config
# -------------------------
git remote rename origin upstream
git checkout -b "$default_branch"
git branch -d "$template"


# -------------------------
# 7. GitHub push option
# -------------------------
read -p "Create GitHub repo and push? (y/n): " push_choice

if [[ "$push_choice" == "y" ]]; then
  gh repo create \
    --remote=origin \
    --push

  echo "GitHub repo created and pushed."
else
  echo "Skipping GitHub push."
fi
if [[ -f setup.sh ]]; then
  ./setup.sh
fi
echo "Done."
