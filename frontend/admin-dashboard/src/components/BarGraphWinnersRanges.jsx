import React, { useEffect, useState } from 'react';
import { Bar } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend } from 'chart.js';
import AnalyticsService from '../services/AnalyticsService';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

const BarGraphWinnersRanges = () => {
    const [data, setData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const result = await AnalyticsService.getWinnersPerRange();
                setData(result);
            } catch (err) {
                setError('Failed to fetch data');
            } finally {
                setLoading(false);
            }
        };
        fetchData();
    }, []);

    if (loading) return <div>Loading...</div>;
    if (error) return <div>{error}</div>;

    const chartData = {
        labels: data.map(item => item.range),
        datasets: [
            {
                label: 'Winners Count',
                data: data.map(item => item.winners_count),
                backgroundColor: [
                    '#2563eb',
                    '#3b82f6',
                    '#60a5fa',
                    '#93c5fd',
                    '#bfdbfe',
                    '#dbeafe',
                ],
                borderColor: [
                    '#2563eb',
                    '#3b82f6',
                    '#60a5fa',
                    '#93c5fd',
                    '#bfdbfe',
                    '#dbeafe',
                ],
                borderWidth: 0,
                borderRadius: 6,
                borderSkipped: false,
                hoverBackgroundColor: [
                    '#1d4ed8',
                    '#2563eb',
                    '#3b82f6',
                    '#60a5fa',
                    '#93c5fd',
                    '#bfdbfe',
                ],
            },
        ],
    };

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                display: false,
            },
            title: {
                display: true,
                text: 'Winners per Range',
                font: {
                    family: 'Inter, sans-serif',
                    size: 16,
                    weight: '600',
                },
                color: '#0f172a',
                padding: {
                    top: 8,
                    bottom: 20,
                },
                align: 'start',
            },
            tooltip: {
                backgroundColor: '#1e293b',
                titleColor: '#ffffff',
                bodyColor: '#ffffff',
                borderColor: '#2563eb',
                borderWidth: 1,
                cornerRadius: 6,
                padding: 12,
                displayColors: false,
                titleFont: {
                    family: 'Inter, sans-serif',
                    size: 13,
                    weight: '600',
                },
                bodyFont: {
                    family: 'Inter, sans-serif',
                    size: 13,
                },
                callbacks: {
                    label: function(context) {
                        return `Winners: ${context.parsed.y}`;
                    }
                }
            },
        },
        scales: {
            x: {
                grid: {
                    display: false,
                },
                border: {
                    display: false,
                },
                ticks: {
                    font: {
                        family: 'Inter, sans-serif',
                        size: 11,
                    },
                    color: '#64748b',
                },
            },
            y: {
                beginAtZero: true,
                grid: {
                    display: true,
                    color: '#f1f5f9',
                    drawBorder: false,
                },
                border: {
                    display: false,
                },
                ticks: {
                    font: {
                        family: 'Inter, sans-serif',
                        size: 11,
                    },
                    color: '#64748b',
                    stepSize: 1,
                    padding: 8,
                },
            },
        },
        animation: {
            duration: 800,
            easing: 'easeInOutQuart',
        },
    };

    return <div className="chart-wrapper"><Bar data={chartData} options={options} /></div>;
};

export default BarGraphWinnersRanges;
