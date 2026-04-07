const express = require('express');
const http = require('http');
const { Server } = require("socket.io");
const cors = require('cors');
const axios = require('axios');
require('dotenv').config();

const app = express();
app.use(cors());
app.use(express.json());

const server = http.createServer(app);
const io = new Server(server, {
    cors: {
        origin: "*",
        methods: ["GET", "POST"]
    }
});

// Middleware to check for API Token
const checkMondayToken = (req, res, next) => {
    if (!process.env.MONDAY_API_TOKEN) {
        console.error("Missing MONDAY_API_TOKEN in .env");
        return res.status(500).json({ error: "Server misconfigured: Missing API Token" });
    }
    next();
};

app.get('/', (req, res) => {
    res.send('Monday.com Dashboard Backend is running');
});

// Fetch All Boards (Name + ID + Workspace)
app.get('/api/boards', checkMondayToken, async (req, res) => {
    try {
        const query = `query {
            boards (limit: 100) {
                id
                name
                workspace {
                    name
                }
            }
        }`;

        const response = await axios.post(
            'https://api.monday.com/v2',
            { query },
            {
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': process.env.MONDAY_API_TOKEN
                }
            }
        );

        if (response.data.errors) {
            return res.status(400).json({ errors: response.data.errors });
        }

        res.json(response.data.data.boards);
    } catch (error) {
        console.error('Error fetching boards:', error.message);
        res.status(500).json({ error: 'Failed to fetch boards' });
    }
});

// Fetch Board Data
app.get('/api/board/:boardId', checkMondayToken, async (req, res) => {
    const boardId = req.params.boardId;
    console.log(`[API] Fetching board details for ID: ${boardId}`);

    try {
        const query = `query {
            boards (ids: [${boardId}]) {
                name
                columns {
                    id
                    title
                    type
                }
                items_page (limit: 50) {
                    items {
                        id
                        name
                        column_values {
                            id
                            text
                            value
                        }
                    }
                }
            }
        }`;

        console.log('[API] Sending GraphQL query to Monday.com...');
        const response = await axios.post(
            'https://api.monday.com/v2',
            { query },
            {
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': process.env.MONDAY_API_TOKEN,
                    'API-Version': '2023-10'
                }
            }
        );

        if (response.data.errors) {
            console.error('[API] GraphQL Errors:', JSON.stringify(response.data.errors, null, 2));
            return res.status(400).json({ errors: response.data.errors });
        }

        if (!response.data.data.boards || response.data.data.boards.length === 0) {
            console.error('[API] No board found with this ID');
            return res.status(404).json({ error: 'Board not found' });
        }

        console.log(`[API] Successfully fetched board: ${response.data.data.boards[0].name}`);
        res.json(response.data.data.boards[0]);
    } catch (error) {
        console.error('[API] Request failed:', error.message);
        if (error.response) {
            console.error('[API] Response data:', JSON.stringify(error.response.data, null, 2));
        }
        res.status(500).json({ error: 'Failed to fetch board data' });
    }
});

// Webhook endpoint for Monday.com
app.post('/webhook', (req, res) => {
    console.log('Webhook received:', JSON.stringify(req.body, null, 2));

    // Challenge for Monday.com webhook verification
    if (req.body.challenge) {
        return res.json({ challenge: req.body.challenge });
    }

    // Emit event to frontend
    const event = req.body.event;
    if (event) {
        io.emit('monday_event', event);
    } else {
        io.emit('monday_event', req.body);
    }

    res.status(200).send('OK');
});

io.on('connection', (socket) => {
    console.log('Client connected');
    socket.on('disconnect', () => {
        console.log('Client disconnected');
    });
});

const PORT = process.env.PORT || 3001;
server.listen(PORT, () => {
    console.log(`Server is running on port ${PORT}`);
});
