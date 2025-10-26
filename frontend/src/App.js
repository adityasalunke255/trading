import React, { useState, useEffect } from 'react';
import axios from 'axios';
import '@/App.css';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, ComposedChart, Bar, Candlestick } from 'recharts';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [strategies, setStrategies] = useState([]);
  const [selectedSymbol, setSelectedSymbol] = useState('NIFTY');
  const [selectedStrategy, setSelectedStrategy] = useState('');
  const [marketData, setMarketData] = useState([]);
  const [backtestResult, setBacktestResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [chatMessages, setChatMessages] = useState([]);
  const [chatInput, setChatInput] = useState('');
  const [activeTab, setActiveTab] = useState('chart');

  useEffect(() => {
    loadStrategies();
    loadMarketData('NIFTY');
  }, []);

  const loadStrategies = async () => {
    try {
      const response = await axios.get(`${API}/strategies`);
      setStrategies(response.data.strategies);
      if (response.data.strategies.length > 0) {
        setSelectedStrategy(response.data.strategies[0].id);
      }
    } catch (error) {
      console.error('Error loading strategies:', error);
    }
  };

  const loadMarketData = async (symbol) => {
    try {
      setLoading(true);
      const response = await axios.get(`${API}/data/${symbol}`);
      setMarketData(response.data.data);
    } catch (error) {
      console.error('Error loading market data:', error);
      alert('No data found. Please check backend logs.');
    } finally {
      setLoading(false);
    }
  };

  const runBacktest = async () => {
    if (!selectedStrategy) {
      alert('Please select a strategy');
      return;
    }

    try {
      setLoading(true);
      const response = await axios.post(`${API}/backtest`, {
        symbol: selectedSymbol,
        strategy: selectedStrategy,
        initial_capital: 100000
      });
      setBacktestResult(response.data);
      setActiveTab('results');
    } catch (error) {
      console.error('Error running backtest:', error);
      alert('Backtest failed: ' + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const askMentor = async () => {
    if (!chatInput.trim()) return;

    const userMessage = { role: 'user', content: chatInput };
    setChatMessages([...chatMessages, userMessage]);
    setChatInput('');

    try {
      const context = backtestResult ? {
        symbol: backtestResult.symbol,
        strategy: backtestResult.strategy,
        metrics: backtestResult.metrics
      } : { symbol: selectedSymbol };

      const response = await axios.post(`${API}/mentor`, {
        question: chatInput,
        context
      });

      const mentorMessage = { role: 'mentor', content: response.data.response };
      setChatMessages([...chatMessages, userMessage, mentorMessage]);
    } catch (error) {
      console.error('Error asking mentor:', error);
      const errorMessage = { role: 'mentor', content: 'Sorry, I encountered an error. Please try again.' };
      setChatMessages([...chatMessages, userMessage, errorMessage]);
    }
  };

  const handleSymbolChange = (symbol) => {
    setSelectedSymbol(symbol);
    loadMarketData(symbol);
    setBacktestResult(null);
  };

  const MetricCard = ({ label, value, color = 'text-blue-600' }) => (
    <div className="bg-white p-4 rounded-lg shadow-md border border-gray-200">
      <div className="text-sm text-gray-600 mb-1">{label}</div>
      <div className={`text-2xl font-bold ${color}`}>{value}</div>
    </div>
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <div className="bg-white shadow-md">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <span className="text-4xl">📈</span>
              <div>
                <h1 className="text-2xl font-bold text-gray-800">LyraTrade Mentor</h1>
                <p className="text-sm text-gray-600">AI-Powered Trading Research Platform</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <select
                value={selectedSymbol}
                onChange={(e) => handleSymbolChange(e.target.value)}
                className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              >
                <option value="NIFTY">NIFTY</option>
                <option value="BANKNIFTY">BANKNIFTY</option>
              </select>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Content - 2 columns */}
          <div className="lg:col-span-2 space-y-6">
            {/* Tabs */}
            <div className="bg-white rounded-lg shadow-md">
              <div className="border-b border-gray-200">
                <div className="flex space-x-4 px-6">
                  <button
                    onClick={() => setActiveTab('chart')}
                    className={`py-3 px-4 font-medium border-b-2 transition-colors ${
                      activeTab === 'chart'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-500 hover:text-gray-700'
                    }`}
                  >
                    📊 Chart
                  </button>
                  <button
                    onClick={() => setActiveTab('results')}
                    className={`py-3 px-4 font-medium border-b-2 transition-colors ${
                      activeTab === 'results'
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-500 hover:text-gray-700'
                    }`}
                  >
                    🎯 Results
                  </button>
                </div>
              </div>

              <div className="p-6">
                {activeTab === 'chart' && (
                  <div>
                    <h3 className="text-lg font-semibold mb-4">Price Chart - {selectedSymbol}</h3>
                    {loading ? (
                      <div className="flex items-center justify-center h-96">
                        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
                      </div>
                    ) : marketData.length > 0 ? (
                      <ResponsiveContainer width="100%" height={400}>
                        <LineChart data={marketData}>
                          <CartesianGrid strokeDasharray="3 3" />
                          <XAxis
                            dataKey="ts"
                            tickFormatter={(ts) => new Date(ts).toLocaleDateString()}
                          />
                          <YAxis domain={['auto', 'auto']} />
                          <Tooltip
                            labelFormatter={(ts) => new Date(ts).toLocaleString()}
                            formatter={(value) => value.toFixed(2)}
                          />
                          <Legend />
                          <Line type="monotone" dataKey="close" stroke="#3b82f6" strokeWidth={2} dot={false} name="Close" />
                          <Line type="monotone" dataKey="open" stroke="#10b981" strokeWidth={1} dot={false} name="Open" />
                        </LineChart>
                      </ResponsiveContainer>
                    ) : (
                      <div className="text-center py-12 text-gray-500">
                        No data available. Please check if data is loaded.
                      </div>
                    )}
                  </div>
                )}

                {activeTab === 'results' && backtestResult && (
                  <div>
                    <h3 className="text-lg font-semibold mb-4">
                      Backtest Results - {backtestResult.strategy}
                    </h3>

                    {/* Metrics Grid */}
                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                      <MetricCard
                        label="Total Return"
                        value={`${(backtestResult.metrics.total_return * 100).toFixed(2)}%`}
                        color={backtestResult.metrics.total_return > 0 ? 'text-green-600' : 'text-red-600'}
                      />
                      <MetricCard
                        label="Sharpe Ratio"
                        value={backtestResult.metrics.sharpe_ratio.toFixed(2)}
                      />
                      <MetricCard
                        label="Win Rate"
                        value={`${(backtestResult.metrics.win_rate * 100).toFixed(1)}%`}
                      />
                      <MetricCard
                        label="Max Drawdown"
                        value={`${(backtestResult.metrics.max_drawdown * 100).toFixed(2)}%`}
                        color="text-red-600"
                      />
                      <MetricCard
                        label="Num Trades"
                        value={backtestResult.metrics.num_trades}
                      />
                      <MetricCard
                        label="Profit Factor"
                        value={backtestResult.metrics.profit_factor.toFixed(2)}
                      />
                      <MetricCard
                        label="Total PnL"
                        value={`₹${backtestResult.metrics.total_pnl.toFixed(0)}`}
                        color={backtestResult.metrics.total_pnl > 0 ? 'text-green-600' : 'text-red-600'}
                      />
                      <MetricCard
                        label="Expectancy"
                        value={`₹${backtestResult.metrics.expectancy.toFixed(2)}`}
                      />
                    </div>

                    {/* Equity Curve */}
                    <div className="mt-6">
                      <h4 className="font-semibold mb-3">Equity Curve</h4>
                      <ResponsiveContainer width="100%" height={300}>
                        <LineChart data={backtestResult.equity_curve}>
                          <CartesianGrid strokeDasharray="3 3" />
                          <XAxis dataKey="index" />
                          <YAxis />
                          <Tooltip formatter={(value) => `₹${value.toFixed(2)}`} />
                          <Line
                            type="monotone"
                            dataKey="equity"
                            stroke="#10b981"
                            strokeWidth={2}
                            dot={false}
                          />
                        </LineChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                )}

                {activeTab === 'results' && !backtestResult && (
                  <div className="text-center py-12 text-gray-500">
                    No backtest results yet. Run a backtest to see results.
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Sidebar - 1 column */}
          <div className="space-y-6">
            {/* Strategy Selection */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-lg font-semibold mb-4">🎯 Strategy</h3>
              <select
                value={selectedStrategy}
                onChange={(e) => setSelectedStrategy(e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent mb-4"
              >
                {strategies.map((strategy) => (
                  <option key={strategy.id} value={strategy.id}>
                    {strategy.name}
                  </option>
                ))}
              </select>

              {selectedStrategy && strategies.find(s => s.id === selectedStrategy) && (
                <div className="bg-gray-50 p-3 rounded-lg mb-4">
                  <p className="text-sm text-gray-700">
                    {strategies.find(s => s.id === selectedStrategy).description}
                  </p>
                </div>
              )}

              <button
                onClick={runBacktest}
                disabled={loading}
                className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-400 text-white font-semibold py-3 px-4 rounded-lg transition-colors"
              >
                {loading ? '⏳ Running...' : '🚀 Run Backtest'}
              </button>
            </div>

            {/* AI Mentor Chat */}
            <div className="bg-white rounded-lg shadow-md p-6">
              <h3 className="text-lg font-semibold mb-4">🧠 AI Mentor</h3>

              <div className="border border-gray-200 rounded-lg mb-4 h-64 overflow-y-auto p-4 bg-gray-50">
                {chatMessages.length === 0 ? (
                  <div className="text-center text-gray-500 text-sm">
                    Ask me anything about trading strategies!
                  </div>
                ) : (
                  <div className="space-y-3">
                    {chatMessages.map((msg, idx) => (
                      <div
                        key={idx}
                        className={`p-3 rounded-lg ${
                          msg.role === 'user'
                            ? 'bg-blue-100 ml-8'
                            : 'bg-green-100 mr-8'
                        }`}
                      >
                        <div className="text-xs font-semibold mb-1">
                          {msg.role === 'user' ? '👤 You' : '🧠 Mentor'}
                        </div>
                        <div className="text-sm">{msg.content}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex space-x-2">
                <input
                  type="text"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyPress={(e) => e.key === 'Enter' && askMentor()}
                  placeholder="Ask a question..."
                  className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
                <button
                  onClick={askMentor}
                  className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg transition-colors"
                >
                  💬
                </button>
              </div>

              <div className="mt-3 space-y-2">
                <p className="text-xs text-gray-600 font-semibold">Quick Questions:</p>
                {['Explain these results', 'How to improve?', 'What are the risks?'].map((q) => (
                  <button
                    key={q}
                    onClick={() => {
                      setChatInput(q);
                      setTimeout(askMentor, 100);
                    }}
                    className="w-full text-left text-xs px-3 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;