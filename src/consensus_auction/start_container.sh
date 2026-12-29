#!/bin/bash
# Loads the Lab 4 packages from the laptop into the Docker container.
# Run it on the laptop:
#
#   ./start_container.sh            start the container, upload and build the packages, and open
#                                   a terminal in it. The results are copied back when you leave.
#   ./start_container.sh upload     only upload and build again (after you changed something)
#   ./start_container.sh results    only copy the results to the laptop
set -e

CONTAINER_NAME="mrs_hero_container"

# This script is in src/consensus_auction, so the packages are one folder higher
PACKAGE_FOLDER="$(cd "$(dirname "$0")" && pwd)"
SRC_FOLDER="$(dirname "$PACKAGE_FOLDER")"
RESULTS_FOLDER="$PACKAGE_FOLDER/results"

check_changes_in_container() {
    # The upload replaces the copy in the container. If somebody edited a file there after the
    # last upload (for example with VS Code), ask first.
    CHANGED_FILES=$(docker exec "$CONTAINER_NAME" bash -c \
        "cd ~/ros2_ws/src && [ -f ~/.lab4_uploaded ] && find consensus_auction consensus_auction_msgs \
         -type f -newer ~/.lab4_uploaded -not -path '*__pycache__*' 2>/dev/null || true")
    if [ -n "$CHANGED_FILES" ]; then
        echo "These files were changed inside the container. The upload would delete the changes:"
        echo "$CHANGED_FILES"
        read -r -p "Delete them and upload? [y/N] " ANSWER || true
        if [ "$ANSWER" != "y" ]; then
            echo "Nothing was uploaded."
            exit 1
        fi
    fi
}

upload_packages() {
    check_changes_in_container
    echo "Uploading consensus_auction and consensus_auction_msgs ..."
    # Remove the old copy first, so that files you deleted on the laptop also disappear. The old
    # build must go too: it has links to the deleted files, and then the new build fails.
    docker exec "$CONTAINER_NAME" bash -c "cd ~/ros2_ws && rm -rf src/consensus_auction src/consensus_auction_msgs \
        build/consensus_auction install/consensus_auction"
    tar -C "$SRC_FOLDER" --exclude=results --exclude=__pycache__ -cf - consensus_auction consensus_auction_msgs \
        | docker exec -i "$CONTAINER_NAME" tar -C /root/ros2_ws/src --no-same-owner -xf -
    # Remember the time of this upload, for check_changes_in_container
    docker exec "$CONTAINER_NAME" touch /root/.lab4_uploaded

    # networkx is not in the image. It is installed only once.
    docker exec "$CONTAINER_NAME" bash -c \
        "python3 -c 'import networkx' 2>/dev/null || pip install --no-deps networkx"

    echo "Building ..."
    docker exec "$CONTAINER_NAME" bash -c \
        "source /opt/ros/humble/setup.bash && cd ~/ros2_ws && source install/setup.bash \
         && colcon build --symlink-install --packages-select consensus_auction_msgs consensus_auction"
}

copy_results() {
    mkdir -p "$RESULTS_FOLDER"
    docker exec "$CONTAINER_NAME" mkdir -p /root/lab4_results
    docker cp "$CONTAINER_NAME":/root/lab4_results/. "$RESULTS_FOLDER" > /dev/null
    echo "The results are in $RESULTS_FOLDER"
}

# Does nothing if the container is already running
docker start "$CONTAINER_NAME" > /dev/null

if [ "$1" = "upload" ]; then
    upload_packages
elif [ "$1" = "results" ]; then
    copy_results
elif [ -z "$1" ]; then
    upload_packages
    echo "You are now in the container. Type exit to leave."
    # "|| true": also copy the results when the last command in the container failed
    docker exec -it --workdir /root/ros2_ws "$CONTAINER_NAME" bash || true
    copy_results
else
    echo "Unknown option: $1 (use upload, results, or nothing)"
    exit 1
fi
