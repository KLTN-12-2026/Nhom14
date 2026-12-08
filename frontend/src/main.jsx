import ReactDOM from 'react-dom/client';
import './styles/index.css';
import App from './App';
import { applySeason } from './theme/seasonTheme';

// Apply seasonal theme before first paint.
applySeason();

ReactDOM.createRoot(document.getElementById('root')).render(
    <App />
);