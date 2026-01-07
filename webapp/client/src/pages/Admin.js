import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";

function Admin() {
  const navigate = useNavigate();
  const [users, setUsers] = useState([]);
  const [editingUserId, setEditingUserId] = useState(null);
  const [editData, setEditData] = useState({ username: "", role: "" });

  // Fetch users from the server
  const fetchUsers = async () => {
    try {
      const response = await axios.get("http://localhost:5000/api/users");
      setUsers(response.data);
    } catch (error) {
      console.error("Error fetching users:", error);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const handleLogout = () => {
    alert("Admin logged out successfully!");
    navigate("/");
  };

  const startEdit = (user) => {
    setEditingUserId(user.id);
    setEditData({ username: user.username, role: user.role });
  };

  const cancelEdit = () => {
    setEditingUserId(null);
    setEditData({ username: "", role: "" });
  };

  const handleEditChange = (e) => {
    const { name, value } = e.target;
    setEditData((prev) => ({ ...prev, [name]: value }));
  };

  const saveEdit = async (id) => {
    try {
      await axios.put(`http://localhost:5000/api/users/${id}`, editData);
      setEditingUserId(null);
      fetchUsers(); // Refresh data
    } catch (error) {
      console.error("Error updating user:", error);
    }
  };

  const deleteUser = async (id) => {
    if (window.confirm("Are you sure you want to delete this user?")) {
      try {
        await axios.delete(`http://localhost:5000/api/users/${id}`);
        fetchUsers(); // Refresh list
      } catch (error) {
        console.error("Error deleting user:", error);
      }
    }
  };

  return (
    <div>
      {/* Navigation Bar */}
      <nav className="navbar navbar-expand-lg navbar-light bg-light">
        <div className="container-fluid">
          <a className="navbar-brand" href="/admin">
            Admin Dashboard
          </a>
          <button
            className="btn btn-outline-danger ms-auto"
            onClick={handleLogout}
          >
            Log Out
          </button>
        </div>
      </nav>

      {/* Admin Content */}
      <div className="container mt-5">
        <h2 className="text-center">Welcome, Admin!</h2>
        <p>Manage users, view analytics, and perform administrative tasks.</p>
        <div className="mt-4">
          <p>Manage users below:</p>
          <table className="table table-bordered">
            <thead className="table-dark">
              <tr>
                <th>User ID</th>
                <th>Username</th>
                <th>Role</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {users.map((user) => (
                <tr key={user.id}>
                  <td>{user.id}</td>
                  <td>
                    {editingUserId === user.id ? (
                      <input
                        type="text"
                        name="username"
                        value={editData.username}
                        onChange={handleEditChange}
                        className="form-control"
                      />
                    ) : (
                      user.username
                    )}
                  </td>
                  <td>
                    {editingUserId === user.id ? (
                      <select
                        name="role"
                        value={editData.role}
                        onChange={handleEditChange}
                        className="form-select"
                      >
                        <option value="user">User</option>
                        <option value="admin">Admin</option>
                      </select>
                    ) : (
                      user.role
                    )}
                  </td>
                  <td>
                    {editingUserId === user.id ? (
                      <>
                        <button
                          className="btn btn-success btn-sm"
                          onClick={() => saveEdit(user.id)}
                        >
                          Save
                        </button>
                        <button
                          className="btn btn-secondary btn-sm ms-2"
                          onClick={cancelEdit}
                        >
                          Cancel
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          className="btn btn-warning btn-sm"
                          onClick={() => startEdit(user)}
                        >
                          Edit
                        </button>
                        <button
                          className="btn btn-danger btn-sm ms-2"
                          onClick={() => deleteUser(user.id)}
                        >
                          Delete
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
              {users.length === 0 && (
                <tr>
                  <td colSpan="4" className="text-center">
                    No users found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default Admin;
