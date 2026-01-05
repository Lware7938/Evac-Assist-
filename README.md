# SafeEscape - Emergency Evacuation Assistant

SafeEscape (EvacAssist) is a comprehensive emergency evacuation assistance web application designed to help families, schools, and municipalities coordinate during weather-related disasters and emergencies. The app provides real-time weather alerts, evacuation route planning, family member tracking, emergency checklists, and AI-powered emergency analysis.

![SafeEscape Banner](https://images.unsplash.com/photo-1551882547-ff40c63fe5fa?w=1200&h=300&fit=crop)

## Features

### Core Functionality
- **Real-Time Weather Alerts** - Integration with OpenWeatherMap API for current conditions and emergency alerts
- **Family Group Management** - Create and join family groups for coordinated emergency response
- **Member Location Tracking** - Real-time location sharing and status updates via WebSocket
- **Evacuation Planning** - Create and manage evacuation routes with Google Maps integration
- **AI-Powered Analysis** - Claude AI provides emergency situation analysis and route recommendations
- **Emergency Checklists** - Pre-built and customizable checklists for various emergency types
- **Slack Notifications** - Emergency alerts sent to configured Slack channels
- **PWA Support** - Offline functionality for when network connectivity is limited

### User Experience
- **Responsive Design** - Works seamlessly on mobile, tablet, and desktop devices
- **Accessibility** - Built with ARIA labels and keyboard navigation support
- **Real-Time Updates** - WebSocket integration for instant family member status changes
- **Intuitive Interface** - Clean, modern UI built with Radix UI components and Tailwind CSS

## Tech Stack

### Frontend
- **React 18** with TypeScript
- **Vite** - Fast build tool and development server
- **Wouter** - Lightweight client-side routing
- **TanStack Query** - Server state management and caching
- **Tailwind CSS** - Utility-first CSS framework
- **Radix UI** - Accessible component primitives
- **shadcn/ui** - High-quality component library

### Backend
- **Node.js** with Express and TypeScript
- **PostgreSQL** via Neon serverless database
- **Drizzle ORM** - Type-safe database operations
- **WebSocket** (ws) - Real-time bidirectional communication
- **Express Session** - Session-based authentication
- **Scrypt** - Secure password hashing

### External APIs
- **Google Maps API** - Maps, geocoding, and directions
- **OpenWeatherMap API** - Weather data and alerts
- **Anthropic Claude AI** - Emergency analysis and recommendations
- **Slack Web API** - Team notifications

## Project Structure

```
├── client/                 # Frontend React application
│   ├── public/            # Static assets
│   │   ├── manifest.json  # PWA manifest
│   │   └── sw.js          # Service worker
│   └── src/
│       ├── components/    # React components
│       │   ├── ui/        # Reusable UI components
│       │   └── Layout.tsx # Main layout wrapper
│       ├── contexts/      # React contexts
│       │   ├── AuthContext.tsx
│       │   └── WebSocketContext.tsx
│       ├── lib/           # Utilities and API client
│       │   ├── api.ts     # API functions
│       │   └── utils.ts   # Helper functions
│       ├── pages/         # Page components
│       │   ├── LandingPage.tsx
│       │   ├── LoginPage.tsx
│       │   ├── RegisterPage.tsx
│       │   ├── DashboardPage.tsx
│       │   ├── FamilyGroupsPage.tsx
│       │   ├── EvacuationPage.tsx
│       │   └── ResourcesPage.tsx
│       ├── App.tsx        # Main app component
│       └── main.tsx       # Entry point
├── server/                # Backend Express application
│   ├── routes/           # API route handlers
│   │   ├── auth.ts       # Authentication
│   │   ├── family.ts     # Family groups
│   │   ├── weather.ts    # Weather data
│   │   ├── evacuation.ts # Evacuation plans
│   │   ├── ai.ts         # AI analysis
│   │   ├── checklists.ts # Emergency checklists
│   │   └── notifications.ts # Slack alerts
│   ├── auth.ts           # Password hashing utilities
│   ├── middleware.ts     # Express middleware
│   └── index.ts          # Server entry point
├── db/                   # Database schema and config
│   ├── schema.ts         # Drizzle schema definitions
│   └── index.ts          # Database connection
└── package.json          # Dependencies and scripts
```

## Setup Instructions

### Prerequisites
- Node.js 18+ and npm
- PostgreSQL database (or Neon account)
- API keys for:
  - Google Maps API
  - OpenWeatherMap API
  - Anthropic API
  - Slack Bot Token (optional)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd Evac-Assist-
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Set up environment variables**

   Create a `.env` file in the root directory:
   ```bash
   cp .env.example .env
   ```

   Fill in your API keys and database URL:
   ```env
   # Database
   DATABASE_URL=postgresql://user:password@localhost:5432/evacassist

   # API Keys
   GOOGLE_MAPS_API_KEY=your_google_maps_api_key
   OPENWEATHER_API_KEY=your_openweather_api_key
   ANTHROPIC_API_KEY=your_anthropic_api_key
   SLACK_BOT_TOKEN=your_slack_bot_token
   SLACK_CHANNEL_ID=your_slack_channel_id

   # Session
   SESSION_SECRET=your_random_session_secret

   # Server
   PORT=5000
   NODE_ENV=development
   ```

4. **Set up the database**
   ```bash
   npm run db:push
   ```

5. **Start the development server**
   ```bash
   npm run dev
   ```

   The app will be available at `http://localhost:5000`

### Production Build

1. **Build the application**
   ```bash
   npm run build
   ```

2. **Start the production server**
   ```bash
   npm start
   ```

## API Keys Setup Guide

### Google Maps API
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the following APIs:
   - Maps JavaScript API
   - Geocoding API
   - Directions API
4. Create credentials (API key)
5. Add the key to your `.env` file

### OpenWeatherMap API
1. Sign up at [OpenWeatherMap](https://openweathermap.org/api)
2. Subscribe to the One Call API 3.0 (free tier available)
3. Copy your API key
4. Add the key to your `.env` file

### Anthropic API
1. Sign up at [Anthropic](https://www.anthropic.com/)
2. Get your API key from the dashboard
3. Add the key to your `.env` file

### Slack (Optional)
1. Create a Slack app at [Slack API](https://api.slack.com/apps)
2. Add Bot Token Scopes: `chat:write`, `chat:write.public`
3. Install the app to your workspace
4. Copy the Bot User OAuth Token
5. Get the channel ID where you want alerts sent
6. Add both to your `.env` file

## Usage

### Getting Started

1. **Create an Account**
   - Visit the landing page and click "Get Started"
   - Fill in your username, password, and optional contact info
   - You'll be automatically logged in

2. **Create a Family Group**
   - Navigate to "Family Groups"
   - Click "Create Group" and give it a name
   - Share the invite code with family members

3. **Join a Group**
   - Click "Join Group" in Family Groups
   - Enter the invite code provided by the group owner

4. **Plan an Evacuation Route**
   - Go to "Evacuation" page
   - Select a family group
   - Click "Create Plan"
   - Enter origin and destination addresses
   - The system will calculate the best route

5. **Use Emergency Checklists**
   - Visit "Resources" page
   - Click "Load Default Templates" for pre-built checklists
   - Check off items as you complete them
   - Track progress for each checklist

6. **Monitor Weather**
   - The Dashboard shows current weather conditions
   - Weather alerts will appear automatically
   - Real-time updates via WebSocket connection

## Features in Detail

### Real-Time Communication
The app uses WebSocket for instant updates:
- Family member location changes
- Emergency alerts
- Status updates

### AI-Powered Recommendations
Claude AI analyzes:
- Emergency situations
- Weather conditions
- Available evacuation routes
- Family member locations

Provides:
- Immediate safety recommendations
- Evacuation priority levels
- Route suggestions
- Communication plans

### Offline Support
PWA features enable:
- Cached resources for offline access
- Service worker for background sync
- Installable on mobile devices
- Works in low/no connectivity scenarios

### Security
- Session-based authentication
- Scrypt password hashing with salt
- Protected API routes
- HTTPS-only cookies in production

## Development

### Available Scripts

- `npm run dev` - Start development server with hot reload
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm run db:push` - Push schema changes to database
- `npm run db:studio` - Open Drizzle Studio
- `npm run db:generate` - Generate migration files

### Adding New Features

1. **Backend Routes**: Add new route handlers in `server/routes/`
2. **Frontend Pages**: Create new pages in `client/src/pages/`
3. **Database Schema**: Update `db/schema.ts` and run `npm run db:push`
4. **API Functions**: Add client-side API calls in `client/src/lib/api.ts`

## Deployment

### Recommended Platforms
- **Frontend & Backend**: Vercel, Railway, Render
- **Database**: Neon, Supabase, Railway
- **Environment Variables**: Set all `.env` variables in your hosting platform

### Environment Variables for Production
Ensure all required environment variables are set:
- `DATABASE_URL`
- `GOOGLE_MAPS_API_KEY`
- `OPENWEATHER_API_KEY`
- `ANTHROPIC_API_KEY`
- `SESSION_SECRET` (use a strong random string)
- `NODE_ENV=production`

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - feel free to use this project for your own purposes.

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Contact the development team

## Acknowledgments

- Built with modern web technologies
- Powered by Anthropic's Claude AI
- Weather data from OpenWeatherMap
- Maps by Google Maps Platform
- UI components from Radix UI and shadcn/ui

---

**Stay Safe. Stay Prepared. Stay Connected.**
