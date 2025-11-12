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
        labels: data.map(item => `Day ${item.campaign_day}`),
        datasets: [
            {
                label: 'Winners Count',
                data: data.map(item => parseInt(item.winners_count, 10)),
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.08)',
                borderWidth: 2,
                tension: 0.4,
                fill: true,
                pointBackgroundColor: '#2563eb',
                pointBorderColor: '#ffffff',
                pointBorderWidth: 2,
                pointRadius: 4,
                pointHoverRadius: 6,
                pointHoverBackgroundColor: '#1d4ed8',
                pointHoverBorderColor: '#ffffff',
                pointHoverBorderWidth: 2,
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
                text: 'Winners per Day',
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
                    title: function(context) {
                        const index = context[0].dataIndex;
                        const item = data[index];
                        const campaignDay = `Day ${item.campaign_day}`;
                        const date = item.day ? new Date(item.day).toLocaleDateString() : 'N/A';
                        return `${campaignDay} (${date})`;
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
                    maxRotation: 45,
                    minRotation: 0,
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
        elements: {
            point: {
                hoverBorderWidth: 2,
            },
        },
        interaction: {
            intersect: false,
            mode: 'index',
        },
    };

    return <div className="chart-wrapper"><Line data={chartData} options={options} /></div>;
};

export default CourbeGraphWinnersByDate;
