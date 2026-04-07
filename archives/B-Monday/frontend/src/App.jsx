import React, { useEffect, useState } from 'react';
import io from 'socket.io-client';

const socket = io('http://localhost:3001');

function App() {
  const [isConnected, setIsConnected] = useState(socket.connected);
  const [events, setEvents] = useState([]);
  const [boardId, setBoardId] = useState('');
  const [boards, setBoards] = useState([]);
  const [boardData, setBoardData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    // Socket connection
    function onConnect() { setIsConnected(true); }
    function onDisconnect() { setIsConnected(false); }
    function onEvent(value) {
      console.log('Received event:', value);
      setEvents(prev => [value, ...prev]);
    }

    socket.on('connect', onConnect);
    socket.on('disconnect', onDisconnect);
    socket.on('event', onEvent);

    // Fetch available boards on mount
    fetchBoardsList();

    return () => {
      socket.off('connect', onConnect);
      socket.off('disconnect', onDisconnect);
      socket.off('event', onEvent);
    };
  }, []);

  const fetchBoardsList = async () => {
    try {
      const res = await fetch('http://localhost:3001/api/boards');
      if (res.ok) {
        const data = await res.json();
        setBoards(data);
        // Auto-select first board if available
        if (data.length > 0) setBoardId(data[0].id);
      }
    } catch (e) {
      console.error("Failed to fetch boards list", e);
    }
  };

  const fetchBoard = async () => {
    if (!boardId) return;
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`http://localhost:3001/api/board/${boardId}`);
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.error || 'Failed to fetch board');
      }
      const data = await response.json();
      setBoardData(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      <header className="header glass-panel">
        <h1 className="title">Live Monitor</h1>
        <div className="header-controls">
          <div className="input-group">
            <select
              value={boardId}
              onChange={(e) => setBoardId(e.target.value)}
              className="glass-input"
              style={{ minWidth: '200px' }}
            >
              <option value="" disabled>Select a Board</option>
              {boards.map(b => (
                <option key={b.id} value={b.id}>
                  {b.name} {b.workspace ? `(${b.workspace.name})` : '(Main)'}
                </option>
              ))}
            </select>
            <button onClick={fetchBoard} disabled={loading} className="glass-button">
              {loading ? 'Load Board' : 'Load Board'}
            </button>
          </div>
          <div className={`status-badge ${!isConnected ? 'disconnected' : ''}`}>
            <div className="status-dot"></div>
            {isConnected ? 'LIVE' : 'OFFLINE'}
          </div>
        </div>
      </header>

      <main>
        {error && <div className="glass-panel error-banner">{error}</div>}

        {boardData && (
          <section className="board-section glass-panel">
            <h2 className="section-title">{boardData.name}</h2>
            <div className="table-container">
              <table className="board-table">
                <thead>
                  <tr>
                    <th>Item Name</th>
                    {boardData.columns.map(col => (
                      <th key={col.id}>{col.title}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {boardData.items_page.items.map(item => (
                    <tr key={item.id}>
                      <td className="item-name">{item.name}</td>
                      {boardData.columns.map(col => {
                        const val = item.column_values.find(v => v.id === col.id);
                        return (
                          <td key={col.id}>
                            {val ? (val.text || (val.value ? JSON.parse(val.value) : '-')) : '-'}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}

        <h2 className="section-title">Live Feed</h2>
        {events.length === 0 ? (
          <div className="glass-panel empty-state">
            <p>Waiting for updates...</p>
          </div>
        ) : (
          <div className="updates-grid">
            {events.map((event, index) => (
              <div key={index} className="update-card glass-panel">
                <div className="card-header">
                  <span>{new Date().toLocaleTimeString()}</span>
                  <span>{event.type || 'Update'}</span>
                </div>
                <div className="card-content">
                  <div className="card-title">
                    {event.pulseName || `Item #${event.pulseId}`}
                  </div>
                  <div className="card-meta">
                    {event.columnTitle && (
                      <span>
                        Column: <span className="highlight">{event.columnTitle}</span>
                      </span>
                    )}
                    {event.value && (
                      <span>
                        Value: <span className="highlight">{typeof event.value === 'object' ? JSON.stringify(event.value) : event.value}</span>
                      </span>
                    )}
                  </div>
                  {/* Debug Info */}
                  {/* <pre style={{fontSize: '10px', marginTop: '10px'}}>{JSON.stringify(event, null, 2)}</pre>  */}
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
