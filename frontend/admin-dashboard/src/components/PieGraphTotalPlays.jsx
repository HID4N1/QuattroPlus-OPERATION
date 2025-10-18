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
                    'rgba(255, 99, 132, 0.8)',
                    'rgba(54, 162, 235, 0.8)',
                    'rgba(255, 206, 86, 0.8)',
                    'rgba(75, 192, 192, 0.8)',
                    'rgba(153, 102, 255, 0.8)',
                    'rgba(255, 159, 64, 0.8)',
                ],
                borderColor: [
                    'rgba(255, 99, 132, 1)',
                    'rgba(54, 162, 235, 1)',
                    'rgba(255, 206, 86, 1)',
                    'rgba(75, 192, 192, 1)',
                    'rgba(153, 102, 255, 1)',
                    'rgba(255, 159, 64, 1)',
                ],
                borderWidth: 1,
            },
        ],
    };

    const options = {
        responsive: true,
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
                        size: 12,
                        family: 'Inter, sans-serif',
                    },
                    padding: 20,
                    usePointStyle: true,
                },
            },
            title: {
                display: true,
                text: 'Total Plays per Point of Sale',
                font: {
                    size: 16,
                    weight: 'bold',
                    family: 'Inter, sans-serif',
                },
                padding: {
                    top: 10,
                    bottom: 30,
                },
            },
            tooltip: {
                backgroundColor: 'rgba(0, 0, 0, 0.8)',
                titleColor: '#fff',
                bodyColor: '#fff',
                callbacks: {
                    label: function(context) {
                        return `${context.label}: ${context.parsed} plays`;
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
