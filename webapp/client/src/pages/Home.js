
import React, { useState, useEffect } from 'react';
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMapEvents, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import '../styles/App.css';

const Home = () => {
  // Array of node objects fetched from the database, each containing: id, name, latitude, longitude, color, userId
  const [nodes, setNodes] = useState([]);
  
  // Text input value for the name of a new node to be created
  const [nodeName, setNodeName] = useState('');
  
  // Manual latitude and longitude input values for new nodes
  const [nodeLatitude, setNodeLatitude] = useState('');
  const [nodeLongitude, setNodeLongitude] = useState('');
  
  // Color picker value for the color of a new node (hex color string, defaults to red)
  const [nodeColor, setNodeColor] = useState('#ff0000');
  
  // Boolean flag indicating whether the app is in "add mode" (click map to add nodes)
  const [isAddMode, setIsAddMode] = useState(false);
  
  // Boolean flag indicating whether the app is in "delete mode" (click nodes to delete them)
  const [isDeleteMode, setIsDeleteMode] = useState(false);
  
  // Text input value for location search queries (city names, addresses, landmarks, etc.)
  const [searchLocation, setSearchLocation] = useState('');
  
  // Current map center coordinates as [latitude, longitude] array (defaults to Ames, Iowa)
  const [mapCenter, setMapCenter] = useState([42.0308, -93.6319]);
  
  // Current map zoom level (1-20, where higher numbers are more zoomed in)
  const [mapZoom, setMapZoom] = useState(12);
  
  // Boolean flag to control when the map view should be programmatically updated (prevents unwanted view resets) should only be true when searching for a location
  const [shouldUpdateMapView, setShouldUpdateMapView] = useState(false);
  
  // State to track drone connection status
  const [connectedValue, setConnectedValue] = useState(null);

  // Get logged-in userId from localStorage
  const userId = parseInt(localStorage.getItem('userId'));
  
  // Debug logging to check userId
  console.log('Retrieved userId from localStorage:', localStorage.getItem('userId'));
  console.log('Parsed userId:', userId);

  useEffect(() => {
    // Fetch nodes from backend filtered by user_id
    if (userId) {
      fetch(`http://localhost:5000/api/nodes?user_id=${userId}`)
        .then((res) => res.json())
        .then((data) => {
          // Data order: Id, name, latitude, longitude, color, user Id
          const formatted = data.map((node) => ({
            id: node.Id || node.id, // in case the backend returns lowercase
            name: node.name,
            latitude: node.latitude,
            longitude: node.longitude,
            color: node.color,
            userId: node.user_id
          }));
          setNodes(formatted);
          console.log('Fetched nodes:', formatted);
        })
        .catch((err) => console.error('Failed to fetch nodes:', err));
    }
  }, [userId]);

  // Function to check drone connection status
  const checkDroneConnection = async () => {
    try {
      const response = await fetch('http://localhost:5000/api/connected');
      if (response.ok) {
        const data = await response.json();
        const newConnectedValue = data.connected || data.value || data; // Handle different response formats
        console.log('Drone connection check, new value:', newConnectedValue);
        
        // Check if value incremented (drone connected)
        if (connectedValue !== null && newConnectedValue > connectedValue) {
          alert('🚁 Drone Connected Successfully!');
          console.log('Drone connected! Value incremented from', connectedValue, 'to', newConnectedValue);
        }
        
        setConnectedValue(newConnectedValue);
      }
    } catch (error) {
      console.error('Failed to check drone connection:', error);
    }
  };

  // Set up polling for drone connection status
  useEffect(() => {
    // Initial check
    checkDroneConnection();
    
    // Poll every 3 seconds
    const interval = setInterval(checkDroneConnection, 3000);
    
    // Cleanup interval on component unmount
    return () => clearInterval(interval);
  }, [connectedValue]);

  // Component to handle map clicks
  const MapClickHandler = () => {
    useMapEvents({
      click(e) {
        if (isAddMode && nodeName.trim()) {
          const { lat, lng } = e.latlng;
          addNodeToDatabase(lat, lng);
        } else if (isAddMode && !nodeName.trim()) {
          alert('Please enter a node name before adding a node to the map.');
        }
      }
    });
    return null;
  };

  // Component to update map view when search results change
  const MapUpdater = () => {
    const map = useMap();
    
    useEffect(() => {
      if (shouldUpdateMapView) {
        map.setView(mapCenter, mapZoom);
        setShouldUpdateMapView(false); // Reset the flag after updating
      }
    }, [map, mapCenter, mapZoom, shouldUpdateMapView]);
    
    return null;
  };

  // Function to add node to database
  const addNodeToDatabase = async (latitude, longitude) => {
    try {
      // Validate all required fields before sending
      if (!nodeName || !nodeName.trim()) {
        alert('Node name is required');
        return;
      }
      
      if (latitude === null || latitude === undefined || longitude === null || longitude === undefined) {
        alert('Latitude and longitude are required');
        return;
      }
      
      if (isNaN(latitude) || isNaN(longitude)) {
        alert('Latitude and longitude must be valid numbers');
        return;
      }
      
      if (!userId || isNaN(userId)) {
        alert('User not logged in or invalid user ID. Please log in again.');
        return;
      }
      
      const requestData = {
        name: nodeName.trim(),
        latitude: parseFloat(latitude),
        longitude: parseFloat(longitude),
        color: nodeColor,
        user_id: userId,
      };
      
      console.log('Sending node data:', requestData);
      
      const response = await fetch('http://localhost:5000/api/nodes', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(requestData),
      });

      if (response.ok) {
        const result = await response.json();
        console.log('Node added successfully:', result);
        
        // Add the new node to the local state
        const newNode = {
          id: result.nodeId,
          name: nodeName,
          latitude: latitude,
          longitude: longitude,
          color: nodeColor,
          userId: userId,
        };
        
        setNodes(prevNodes => [...prevNodes, newNode]);
        
        // Reset form and exit add mode
        setNodeName('');
        setNodeLatitude('');
        setNodeLongitude('');
        setIsAddMode(false);
      } else {
        const error = await response.json();
        console.error('Error adding node:', error);
        alert('Failed to add node: ' + error.error);
      }
    } catch (error) {
      console.error('Network error:', error);
      alert('Failed to add node. Please check your connection.');
    }
  };

  // Function to delete node from database
  const deleteNodeFromDatabase = async (nodeId, nodeName) => {
    const confirmDelete = window.confirm(`Are you sure you want to delete "${nodeName}"?`);
    if (!confirmDelete) return;

    try {
      const response = await fetch(`http://localhost:5000/api/nodes/${nodeId}`, {
        method: 'DELETE',
      });

      if (response.ok) {
        const result = await response.json();
        console.log('Node deleted successfully:', result);
        
        // Remove the node from local state
        setNodes(prevNodes => prevNodes.filter(node => node.id !== nodeId));
        
        // Exit delete mode
        setIsDeleteMode(false);
      } else {
        const error = await response.json();
        console.error('Error deleting node:', error);
        alert('Failed to delete node: ' + error.error);
      }
    } catch (error) {
      console.error('Network error:', error);
      alert('Failed to delete node. Please check your connection.');
    }
  };

  // Handler for the button click - now toggles add mode or adds node directly if coordinates are provided
  const handleAddNode = () => {
    if (!nodeName.trim()) {
      alert('Please enter a node name first.');
      return;
    }
    
    // If both latitude and longitude are provided, add the node directly
    if (nodeLatitude.trim() && nodeLongitude.trim()) {
      const lat = parseFloat(nodeLatitude);
      const lng = parseFloat(nodeLongitude);
      
      if (isNaN(lat) || isNaN(lng)) {
        alert('Please enter valid latitude and longitude values.');
        return;
      }
      
      if (lat < -90 || lat > 90) {
        alert('Latitude must be between -90 and 90.');
        return;
      }
      
      if (lng < -180 || lng > 180) {
        alert('Longitude must be between -180 and 180.');
        return;
      }
      
      addNodeToDatabase(lat, lng);
      // Clear the input fields after adding
      setNodeName('');
      setNodeLatitude('');
      setNodeLongitude('');
      return;
    }
    
    // Otherwise, toggle add mode for map clicking
    setIsDeleteMode(false); // Exit delete mode if entering add mode
    setIsAddMode(!isAddMode);
  };

  // Handler for delete mode toggle
  const handleDeleteMode = () => {
    setIsAddMode(false); // Exit add mode if entering delete mode
    setIsDeleteMode(!isDeleteMode);
  };

  // Function to start mission
  const handleStartMission = async () => {
    try {
      const response = await fetch('http://localhost:5000/api/start', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      if (response.ok) {
        alert('Mission started successfully!');
      } else {
        const error = await response.json();
        alert('Failed to start mission: ' + (error.error || response.statusText));
      }
    } catch (error) {
      alert('Network error: ' + error.message);
    }
  };

  // Function to end mission
  const handleEndMission = async () => {
    try {
      const response = await fetch('http://localhost:5000/api/end', {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
        },
      });
      if (response.ok) {
        alert('Mission ended successfully!');
      } else {
        const error = await response.json();
        alert('Failed to end mission: ' + (error.error || response.statusText));
      }
    } catch (error) {
      alert('Network error: ' + error.message);
    }
  };
  // Function to search for a location using Nominatim (OpenStreetMap geocoding)
  const searchForLocation = async () => {
    if (!searchLocation.trim()) {
      alert('Please enter a location to search for.');
      return;
    }

    try {
      const response = await fetch(
        `https://nominatim.openstreetmap.org/search?format=json&q=${encodeURIComponent(searchLocation)}&limit=1`
      );
      
      if (response.ok) {
        const data = await response.json();
        if (data.length > 0) {
          const { lat, lon } = data[0];
          setMapCenter([parseFloat(lat), parseFloat(lon)]);
          setMapZoom(14); // Zoom in when searching for a specific location
          setShouldUpdateMapView(true); // Trigger map view update
          console.log('Location found:', data[0]);
        } else {
          alert('Location not found. Please try a different search term.');
        }
      } else {
        alert('Failed to search for location. Please try again.');
      }
    } catch (error) {
      console.error('Search error:', error);
      alert('Failed to search for location. Please check your connection.');
    }
  };

  // Handle search on Enter key press
  const handleSearchKeyPress = (e) => {
    if (e.key === 'Enter') {
      searchForLocation();
    }
  };

  // Function to clear the search input
  const clearSearch = () => {
    setSearchLocation('');
  };

  // Handle sign out
  const handleSignOut = () => {
    // Clear user data from localStorage
    localStorage.removeItem('userId');
    localStorage.removeItem('username');
    localStorage.removeItem('role');
    
    // Redirect to login page or refresh to show login
    window.location.href = '/'; // Adjust this path based on your routing setup
  };

  return (
    <div style={{ height: '100vh', width: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Location search bar */}
      <div style={{ 
        padding: '10px', 
        backgroundColor: '#e9ecef', 
        borderBottom: '1px solid #ccc',
        display: 'flex',
        alignItems: 'center',
        gap: '10px'
      }}>
        <span style={{ fontSize: '14px', fontWeight: 'bold', minWidth: '120px' }}>
          Search Location:
        </span>
        <input
          type="text"
          placeholder="Enter city, address, or landmark..."
          value={searchLocation}
          onChange={(e) => setSearchLocation(e.target.value)}
          onKeyPress={handleSearchKeyPress}
          style={{
            padding: '8px',
            fontSize: '14px',
            border: '1px solid #ccc',
            borderRadius: '4px',
            flex: 1,
            minWidth: '300px'
          }}
        />
        <button
          onClick={searchForLocation}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            backgroundColor: '#28a745',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer'
          }}
        >
          Search
        </button>
        <button
          onClick={clearSearch}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            backgroundColor: '#6c757d',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer'
          }}
        >
          Clear
        </button>
      </div>

      {/* Node controls */}
      <div style={{ 
        padding: '10px', 
        backgroundColor: '#f5f5f5', 
        borderBottom: '1px solid #ccc',
        display: 'flex',
        alignItems: 'center',
        gap: '15px'
      }}>
        <input
          type="text"
          placeholder="Enter node name"
          value={nodeName}
          onChange={(e) => setNodeName(e.target.value)}
          style={{
            padding: '8px',
            fontSize: '14px',
            border: '1px solid #ccc',
            borderRadius: '4px',
            minWidth: '200px'
          }}
        />
        
        <input
          type="number"
          placeholder="Latitude"
          value={nodeLatitude}
          onChange={(e) => setNodeLatitude(e.target.value)}
          step="any"
          style={{
            padding: '8px',
            fontSize: '14px',
            border: '1px solid #ccc',
            borderRadius: '4px',
            minWidth: '120px'
          }}
        />
        
        <input
          type="number"
          placeholder="Longitude"
          value={nodeLongitude}
          onChange={(e) => setNodeLongitude(e.target.value)}
          step="any"
          style={{
            padding: '8px',
            fontSize: '14px',
            border: '1px solid #ccc',
            borderRadius: '4px',
            minWidth: '120px'
          }}
        />
        
        <input
          type="color"
          value={nodeColor}
          onChange={(e) => setNodeColor(e.target.value)}
          style={{
            width: '50px',
            height: '35px',
            border: '1px solid #ccc',
            borderRadius: '4px',
            cursor: 'pointer'
          }}
        />
        
        <button
          onClick={handleAddNode}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            backgroundColor: isAddMode ? '#dc3545' : '#007bff',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer'
          }}
        >
          {isAddMode ? 'Cancel Add Mode' : (nodeLatitude.trim() && nodeLongitude.trim() ? 'Add Node at Coordinates' : 'Add Node (Click Map)')}
        </button>

        <button
          onClick={handleDeleteMode}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            backgroundColor: isDeleteMode ? '#dc3545' : '#dc3545',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer',
            opacity: isDeleteMode ? 1 : 0.7
          }}
        >
          {isDeleteMode ? 'Cancel Delete Mode' : 'Delete Node'}
        </button>
        
        {isAddMode && (
          <span style={{ fontSize: '14px', fontStyle: 'italic', color: '#666' }}>
            Click on the map to add a node at that location
          </span>
        )}

        {isDeleteMode && (
          <span style={{ fontSize: '14px', fontStyle: 'italic', color: '#dc3545' }}>
            Click on a node to delete it
          </span>
        )}
        <button
          onClick={handleStartMission}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            backgroundColor: '#28a745',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer',
            marginLeft: '10px'
          }}
        >
          Start Mission
        </button>
        
        <button
          onClick={handleEndMission}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            backgroundColor: '#dc3545',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer',
            marginLeft: '5px'
          }}
        >
          End Mission
        </button>
        <button
          onClick={handleSignOut}
          style={{
            padding: '8px 16px',
            fontSize: '14px',
            backgroundColor: '#dc3545',
            color: 'white',
            border: 'none',
            borderRadius: '4px',
            cursor: 'pointer',
            marginLeft: 'auto'
          }}
        >
          Sign Out
        </button>
      </div>
      
      {/* Map container */}
      <div style={{ flex: 1, width: '100%' }}>
        <MapContainer
          center={mapCenter}
          zoom={mapZoom}
          style={{ height: '100%', width: '100%' }}
        >
        <MapClickHandler />
        <MapUpdater />
        <TileLayer
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />
        {nodes.map(node => (
          <CircleMarker 
            key={node.id} 
            center={[node.latitude, node.longitude]}
            radius={8}
            pathOptions={{
              color: node.color,
              fillColor: node.color,
              fillOpacity: 1,
              weight: 2
            }}
            eventHandlers={{
              click: (e) => {
                if (isDeleteMode) {
                  e.originalEvent.stopPropagation(); // Prevent map click
                  deleteNodeFromDatabase(node.id, node.name);
                }
              }
            }}
          >
            <Tooltip 
              permanent={true} 
              direction="top" 
              offset={[0, -15]}
              className="node-label"
            >
              {node.name}
            </Tooltip>
          </CircleMarker>
        ))}
      </MapContainer>
      </div>
    </div>
  );
};

export default Home;
