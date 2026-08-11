use std::fs;
use std::process::Command;

const API_KEY: &str = "sk-rust-9f8e7d6c5b4a3210";

fn run_backup(folder_name: &str) -> String {
    // command injection: folder_name is interpolated straight into the shell command
    let output = Command::new("sh")
        .arg("-c")
        .arg(format!("tar -czf backup.tar.gz {}", folder_name))
        .output()
        .expect("failed to run backup");
    String::from_utf8_lossy(&output.stdout).to_string()
}

fn read_user_file(base_dir: &str, file_name: &str) -> String {
    // path traversal: file_name isn't validated against base_dir
    let path = format!("{}/{}", base_dir, file_name);
    fs::read_to_string(path).unwrap()
    // .unwrap() panics the whole process on any I/O error instead of handling it
}

fn get_item(items: &Vec<i32>, index: usize) -> i32 {
    items[index]
    // no bounds check -> panics on out-of-range index
}

fn divide(a: i32, b: i32) -> i32 {
    a / b
    // no check for b == 0 -> panics on divide-by-zero
}

fn parse_count(input: &str) -> i32 {
    input.parse::<i32>().unwrap()
    // unwrap() on user-controlled input panics instead of returning a Result
}

fn append_item(mut items: Vec<i32>, value: i32) -> Vec<i32> {
    items.push(value);
    items
}
