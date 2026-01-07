const express = require("express");
const cors = require("cors");
const bodyParser = require("body-parser");
const mysql = require("mysql");

const app = express();

// Middleware
app.use(cors());
app.use(bodyParser.json());

// MySQL connection setup
const db = mysql.createConnection({
  host: "localhost",
  user: "seniorDesign", // your MySQL username
  password: "password", // your MySQL password
  database: "senior_design", // your database name
});

// Connect to MySQL
db.connect((err) => {
  if (err) {
    console.error("Failed to connect to MySQL:", err);
  } else {
    console.log("Connected to MySQL database.");
  }
});

// Login route
app.post("/api/login", (req, res) => {
  const { username, password } = req.body;
  const query =
    "SELECT * FROM senior_design.users WHERE username = ? AND password = ?";
  db.query(query, [username, password], (err, results) => {
    if (err) {
      return res.status(500).json({ error: "Database error" });
    }
    if (results.length === 0) {
      return res.status(401).json({ error: "Invalid credentials" });
    }
    const user = results[0];
    res.json({ id: user.id, username: user.username, role: user.role });
  });
});

// Signup route
app.post("/api/signup", (req, res) => {
  const { username, password, role } = req.body;
  const query = "INSERT INTO users (username, password, role) VALUES (?, ?, ?)";
  db.query(query, [username, password, role], (err, result) => {
    if (err) {
      return res.status(500).json({ error: "Error creating user" });
    }
    res.json({ message: "User created", userId: result.insertId });
  });
});

// Get all users
app.get("/api/users", (req, res) => {
  db.query("SELECT id, username, role FROM users", (err, results) => {
    if (err) {
      console.error("Error fetching users:", err);
      return res.status(500).json({ error: "Failed to fetch users" });
    }
    res.json(results);
  });
});

// Edit a user
app.put("/api/users/:id", (req, res) => {
  const userId = req.params.id;
  const { username, role } = req.body;
  db.query(
    "UPDATE users SET username = ?, role = ? WHERE id = ?",
    [username, role, userId],
    (err, result) => {
      if (err) {
        console.error("Error updating user:", err);
        return res.status(500).json({ error: "Failed to update user" });
      }
      res.json({ message: "User updated successfully" });
    }
  );
});

// Delete a user
app.delete("/api/users/:id", (req, res) => {
  const userId = req.params.id;
  db.query("DELETE FROM users WHERE id = ?", [userId], (err, result) => {
    if (err) {
      console.error("Error deleting user:", err);
      return res.status(500).json({ error: "Failed to delete user" });
    }
    res.json({ message: "User deleted successfully" });
  });
});

// Get nodes (optionally filtered by user_id)
app.get("/api/nodes", (req, res) => {
  const { user_id } = req.query;
  
  let query = "SELECT * FROM nodes";
  let queryParams = [];
  
  if (user_id) {
    query += " WHERE user_id = ?";
    queryParams.push(user_id);
  }
  
  db.query(query, queryParams, (err, results) => {
    if (err) {
      console.error("Error fetching nodes:", err);
      return res.status(500).json({ error: "Failed to fetch nodes" });
    }
    res.json(results);
  });
});

// Add a new node
app.post("/api/nodes", (req, res) => {
  const { name, latitude, longitude, color, user_id } = req.body;
  
  // Validate required fields
  if (!name || !latitude || !longitude || !color || !user_id) {
    return res.status(400).json({ error: "Missing required fields: name, latitude, longitude, color, user_id" });
  }
  
  const query = "INSERT INTO nodes (name, latitude, longitude, color, user_id) VALUES (?, ?, ?, ?, ?)";
  db.query(query, [name, latitude, longitude, color, user_id], (err, result) => {
    if (err) {
      console.error("Error creating node:", err);
      return res.status(500).json({ error: "Failed to create node" });
    }
    res.json({ 
      message: "Node created successfully", 
      nodeId: result.insertId,
      node: { id: result.insertId, name, latitude, longitude, color, user_id }
    });
  });
});

// Delete a node
app.delete("/api/nodes/:id", (req, res) => {
  const nodeId = req.params.id;
  
  // First check if the node exists
  db.query("SELECT * FROM nodes WHERE id = ?", [nodeId], (err, results) => {
    if (err) {
      console.error("Error checking node existence:", err);
      return res.status(500).json({ error: "Database error" });
    }
    
    if (results.length === 0) {
      return res.status(404).json({ error: "Node not found" });
    }
    
    // Delete the node
    db.query("DELETE FROM nodes WHERE id = ?", [nodeId], (err, result) => {
      if (err) {
        console.error("Error deleting node:", err);
        return res.status(500).json({ error: "Failed to delete node" });
      }
      res.json({ message: "Node deleted successfully", nodeId: parseInt(nodeId) });
    });
  });
});

app.put("/api/start/", (req, res) => {
  db.query("Update remote_start SET start = '1'WHERE Id = '0'", (err, result) => {
    if (err) {
      console.error("Error setting remote start:", err);
      return res.status(500).json({ error: "Failed to set remote start" });
    }
    res.json({ message: "Remote start set successfully" });
  });
});

app.put("/api/end/", (req, res) => {
  db.query("Update remote_start SET start = '0'WHERE Id = '0'", (err, result) => {
    if (err) {
      console.error("Error setting remote end:", err);
      return res.status(500).json({ error: "Failed to set remote end" });
    }
    res.json({ message: "Remote end set successfully" });
  });
});

app.get("/api/connected/", (req, res) => {
  db.query("SELECT start FROM remote_start WHERE Id = 1", (err, results) => {
    if (err) {
      console.error("Error fetching connection status:", err);
      return res.status(500).json({ error: "Failed to fetch connection status" });
    }
    if (results.length === 0) {
      return res.status(404).json({ error: "Connection status not found" });
    }
    const startValue = results[0].start;
    res.json(startValue);
  });
});

// Start server
const PORT = 5000;
app.listen(PORT, () => {
  console.log(`Server running on http://localhost:${PORT}`);
});
