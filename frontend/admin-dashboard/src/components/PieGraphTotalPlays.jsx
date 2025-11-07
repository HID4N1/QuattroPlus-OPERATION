import React, { useEffect, useState } from 'react';
import { Pie } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js';
import AnalyticsService from '../services/AnalyticsService';

ChartJS.register(ArcElement, Tooltip, Legend);

const PieGraphTotalPlays = () => {
    const [data, setData] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    useEffect(() => {
        const fetchData = async () => {
            try {
                const result = await AnalyticsService.getTotalPlays();
                // Sort data by total_plays descending for better readability
                result.sort((a, b) => b.total_plays - a.total_plays);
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
        labels: data.map(item => item.name),
        datasets: [
            {
                label: 'Total Plays',
                data: data.map(item => item.total_plays),
                backgroundColor: [
                    '#2563eb',
                    '#3b82f6',
                    '#60a5fa',
                    '#93c5fd',
                    '#bfdbfe',
                    '#dbeafe',
                    '#1d4ed8',
                    '#1e40af',
                ],
                borderColor: '#ffffff',
                borderWidth: 2,
                hoverBorderWidth: 3,
                hoverBorderColor: '#ffffff',
            },
        ],
    };

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        animation: {
            animateScale: true,
            animateRotate: true,
            duration: 800,
            easing: 'easeInOutQuart',
        },
        plugins: {
            legend: {
                position: 'right',
                labels: {
                    font: {
                        size: 12,
                        family: 'Inter, sans-serif',
                        weight: '500',
                    },
                    color: '#1e293b',
                    padding: 12,
                    usePointStyle: true,
                    pointStyle: 'circle',
                    boxWidth: 8,
                    boxHeight: 8,
                },
            },
            title: {
                display: true,
                text: 'Total Plays per Point of Sale',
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
                displayColors: true,
                boxWidth: 12,
                boxHeight: 12,
                boxPadding: 6,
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
                        const total = context.dataset.data.reduce((a, b) => a + b, 0);
                        const percentage = ((context.parsed / total) * 100).toFixed(1);
                        return `${context.parsed} plays (${percentage}%)`;
                    }
                }
            },
        },
        hover: {
            mode: 'nearest',
            intersect: true,
        },
        elements: {
            arc: {
                hoverOffset: 10,
            },
        },
    };

    return <div className="chart-wrapper"><Pie data={chartData} options={options} /></div>;
};

export default PieGraphTotalPlays;
