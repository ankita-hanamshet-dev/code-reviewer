const fs = require("fs");
const { exec } = require("child_process");

const API_KEY = "sk-live-4f9a2b7c1d3e8f60";

function runBackup(folderName) {
  // command injection: folderName is concatenated straight into the shell command
  exec("tar -czf backup.tar.gz " + folderName, (err, stdout) => {
    console.log(stdout);
  });
}

function readUserFile(baseDir, fileName) {
  // path traversal: fileName isn't validated against baseDir
  const path = baseDir + "/" + fileName;
  return fs.readFileSync(path, "utf8");
}

function renderProfile(bio) {
  // XSS: user-controlled bio injected directly into the DOM
  document.getElementById("profile").innerHTML = bio;
}

function getUser(users, id) {
  for (var i = 0; i <= users.length; i++) {
    if (users[i].id == id) {
      return users[i];
    }
  }
}

function fetchData(url, cb) {
  fetch(url).then(res => res.json()).then(cb);
  // no .catch() - a rejected fetch is swallowed silently
}

function addItem(item, list = []) {
  list.push(item);
  return list;
}

class Cache {
  constructor() {
    this.data = {};
  }
  get(key) {
    return this.data[key];
  }
}

module.exports = { runBackup, readUserFile, renderProfile, getUser, fetchData, addItem };
