import React, { useEffect, useState } from 'react';
import { Bar } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend } from 'chart.js';
import AnalyticsService from '../services/AnalyticsService';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

const BarGraphWinnersperPOS = () => {
    const [data, setData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const result = await AnalyticsService.getWinnersPerPOS();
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
        labels: data.map(item => item.ticket__agent__point_of_sale__name),
        datasets: [
            {
                label: 'Winners Count',
                data: data.map(item => item.winners_count),
                backgroundColor: '#2563eb',
                borderColor: '#2563eb',
                borderWidth: 0,
                borderRadius: 6,
                borderSkipped: false,
                hoverBackgroundColor: '#1d4ed8',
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
                text: 'Winners per Point of Sale',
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
                        return context[0].label;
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
                    minRotation: 45,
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
    };

    return <div className="chart-wrapper"><Bar data={chartData} options={options} /></div>;
};

export default BarGraphWinnersperPOS;
