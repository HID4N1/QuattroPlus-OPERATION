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
                backgroundColor: 'rgba(16, 185, 129, 0.8)',
                borderColor: '#059669',
                borderWidth: 2,
                borderRadius: 4,
                borderSkipped: false,
                hoverBackgroundColor: 'rgba(16, 185, 129, 1)',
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
                text: 'Winners per Point of Sale',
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
                borderColor: '#059669',
                borderWidth: 1,
                cornerRadius: 8,
                displayColors: false,
                callbacks: {
                    title: function(context) {
                        return `Point of Sale: ${context[0].label}`;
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
                ticks: {
                    font: {
                        family: 'Inter, sans-serif',
                        size: 12,
                    },
                    color: '#6b7280',
                    maxRotation: 45,
                    minRotation: 45,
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
    };

    return <div className="chart-wrapper"><Bar data={chartData} options={options} /></div>;
};

export default BarGraphWinnersperPOS;
