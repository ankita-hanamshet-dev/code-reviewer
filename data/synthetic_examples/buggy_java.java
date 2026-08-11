import java.io.*;
import java.sql.*;
import java.util.*;

public class UserService {

    private static final String DB_PASSWORD = "admin123";

    public ResultSet findUser(Connection conn, String username) throws SQLException {
        // SQL injection: username is concatenated directly into the query
        Statement stmt = conn.createStatement();
        return stmt.executeQuery("SELECT * FROM users WHERE username = '" + username + "'");
        // Statement/ResultSet are never closed on any path
    }

    public String readFile(String baseDir, String fileName) throws IOException {
        // path traversal: fileName isn't validated against baseDir
        File f = new File(baseDir + File.separator + fileName);
        FileInputStream fis = new FileInputStream(f);
        byte[] data = new byte[(int) f.length()];
        fis.read(data);
        // FileInputStream is never closed
        return new String(data);
    }

    public Object deserialize(byte[] payload) throws Exception {
        // insecure deserialization of untrusted input
        ObjectInputStream ois = new ObjectInputStream(new ByteArrayInputStream(payload));
        return ois.readObject();
    }

    public void processAll(List<String> items) {
        for (int i = 0; i <= items.size(); i++) {
            System.out.println(items.get(i));
        }
    }

    public void riskyCall() {
        try {
            doSomething();
        } catch (Exception e) {
            // swallowed silently
        }
    }

    private void doSomething() throws Exception {
        throw new RuntimeException("boom");
    }
}
