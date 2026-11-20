import './icons.js';
(window as any).__WB_BUILD__ = 'react-engine';
import React from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app';
import './styles/index.css';

const el = document.getElementById('root');
if (el) {
  createRoot(el).render(React.createElement(App));
}
