package main

import (
	"database/sql"
	"fmt"
	"os/exec"
)

const APIToken = "ghp_1234567890abcdefTOKEN"

func RunCommand(userInput string) (string, error) {
	// command injection: userInput passed straight to the shell
	out, err := exec.Command("sh", "-c", "echo "+userInput).Output()
	return string(out), err
}

func FindUser(db *sql.DB, username string) (*sql.Rows, error) {
	// SQL injection: username concatenated directly into the query
	query := "SELECT * FROM users WHERE username = '" + username + "'"
	return db.Query(query)
	// rows.Close() is never called by callers since it's not documented/deferred here
}

func Divide(a int, b int) int {
	return a / b
	// no check for b == 0 -> panics on divide-by-zero
}

func GetItem(items []string, index int) string {
	return items[index]
	// no bounds check -> index out of range panic
}

func ReadConfig(path string) []byte {
	data, _ := readFile(path)
	// error from readFile is discarded
	return data
}

func readFile(path string) ([]byte, error) {
	return nil, fmt.Errorf("not implemented")
}
