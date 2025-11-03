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
                    'rgba(59, 130, 246, 0.8)', // Blue
                    'rgba(16, 185, 129, 0.8)', // Green
                    'rgba(245, 158, 11, 0.8)', // Amber
                    'rgba(239, 68, 68, 0.8)',  // Red
                    'rgba(139, 92, 246, 0.8)', // Purple
                    'rgba(236, 72, 153, 0.8)', // Pink
                    'rgba(6, 182, 212, 0.8)',  // Cyan
                    'rgba(34, 197, 94, 0.8)',  // Lime
                ],
                borderColor: [
                    'rgba(59, 130, 246, 1)',
                    'rgba(16, 185, 129, 1)',
                    'rgba(245, 158, 11, 1)',
                    'rgba(239, 68, 68, 1)',
                    'rgba(139, 92, 246, 1)',
                    'rgba(236, 72, 153, 1)',
                    'rgba(6, 182, 212, 1)',
                    'rgba(34, 197, 94, 1)',
                ],
                borderWidth: 2,
                hoverBorderWidth: 3,
            },
        ],
    };

    const options = {
        responsive: true,
        maintainAspectRatio: false,
        animation: {
            animateScale: true,
            animateRotate: true,
            duration: 1000,
            easing: 'easeInOutQuart',
        },
        plugins: {
            legend: {
                position: 'right',
                labels: {
                    font: {
                        size: 14,
                        family: 'Inter, sans-serif',
                        weight: '500',
                    },
                    padding: 15,
                    usePointStyle: true,
                    boxWidth: 12,
                    boxHeight: 12,
                },
            },
            title: {
                display: true,
                text: 'Total Plays per Point of Sale',
                font: {
                    size: 18,
                    weight: 'bold',
                    family: 'Inter, sans-serif',
                },
                padding: {
                    top: 10,
                    bottom: 20,
                },
            },
            tooltip: {
                backgroundColor: 'rgba(0, 0, 0, 0.9)',
                titleColor: '#fff',
                bodyColor: '#fff',
                cornerRadius: 8,
                displayColors: false,
                callbacks: {
                    label: function(context) {
                        const total = context.dataset.data.reduce((a, b) => a + b, 0);
                        const percentage = ((context.parsed / total) * 100).toFixed(1);
                        return `${context.label}: ${context.parsed} plays (${percentage}%)`;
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
                hoverOffset: 15,
            },
        },
    };

    return <div className="chart-wrapper"><Pie data={chartData} options={options} /></div>;
};

export default PieGraphTotalPlays;
