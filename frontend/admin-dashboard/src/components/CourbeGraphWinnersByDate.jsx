import React, { useEffect, useState } from 'react';
import { Line } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend } from 'chart.js';
import AnalyticsService from '../services/AnalyticsService';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Title, Tooltip, Legend);

const CourbeGraphWinnersByDate = () => {
    const [data, setData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const result = await AnalyticsService.getWinnersPerDay();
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
        labels: data.map(item => new Date(item.day).toLocaleDateString()),
        datasets: [
            {
                label: 'Winners Count',
                data: data.map(item => parseInt(item.winners_count, 10)),
                borderColor: '#1e40af',
                backgroundColor: 'rgba(30, 64, 175, 0.1)',
                borderWidth: 3,
                tension: 0.4,
                fill: true,
                pointBackgroundColor: '#1e40af',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 5,
                pointHoverRadius: 7,
            },
        ],
    };

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                position: 'top',
                labels: {
                    font: {
                        family: 'Inter, sans-serif',
                        size: 14,
                        weight: 'bold',
                    },
                    color: '#374151',
                },
            },
            title: {
                display: true,
                text: 'Winners per Day',
                font: {
                    family: 'Inter, sans-serif',
                    size: 18,
                    weight: 'bold',
                },
                color: '#111827',
                padding: {
                    top: 10,
                    bottom: 30,
                },
            },
            tooltip: {
                backgroundColor: 'rgba(0, 0, 0, 0.8)',
                titleColor: '#ffffff',
                bodyColor: '#ffffff',
                borderColor: '#1e40af',
                borderWidth: 1,
                cornerRadius: 8,
                displayColors: false,
                callbacks: {
                    title: function(context) {
                        return `Date: ${context[0].label}`;
                    },
                    label: function(context) {
                        return `Winners: ${context.parsed.y}`;
                    },
                },
            },
        },
        scales: {
            x: {
                grid: {
                    display: true,
                    color: 'rgba(156, 163, 175, 0.2)',
                },
                ticks: {
                    font: {
                        family: 'Inter, sans-serif',
                        size: 12,
                    },
                    color: '#6b7280',
                },
            },
            y: {
                beginAtZero: true,
                grid: {
                    display: true,
                    color: 'rgba(156, 163, 175, 0.2)',
                },
                ticks: {
                    font: {
                        family: 'Inter, sans-serif',
                        size: 12,
                    },
                    color: '#6b7280',
                    stepSize: 1,
                },
            },
        },
        elements: {
            point: {
                hoverBorderWidth: 3,
            },
        },
    };

    return <div className="chart-wrapper"><Line data={chartData} options={options} /></div>;
};

export default CourbeGraphWinnersByDate;
