#!/bin/bash

API_TOKEN="ghp_shellTokenHardcoded123456"

backup_folder() {
  # command injection: $1 is expanded unquoted straight into the command
  tar -czf backup.tar.gz $1
}

read_user_file() {
  base_dir=$1
  file_name=$2
  # path traversal: file_name isn't validated against base_dir, and unquoted
  cat $base_dir/$file_name
}

cleanup_tmp() {
  # unquoted, unset-if-empty variable -> can expand to `rm -rf /` if TMP_DIR is unset
  rm -rf $TMP_DIR/*
}

check_status() {
  curl -s http://internal-service/status | grep "ok"
  if [ $? = 0 ]; then
    echo "healthy"
  fi
}

process_list() {
  for f in $(ls *.txt); do
    cat $f
  done
}

download_and_run() {
  # fetches and executes a remote script with no integrity check
  curl -s http://example.com/install.sh | bash
}
