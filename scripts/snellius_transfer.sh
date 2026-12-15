ROOT_PATH=$(git rev-parse --show-toplevel)

rsync -av $ROOT_PATH snellius: \
--exclude ".venv" \
--exclude "hemoflow/build" \
--exclude "*__pycache__" \
--exclude ".git*" \
--exclude ".cache"
