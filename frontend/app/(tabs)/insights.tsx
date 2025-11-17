import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
} from 'react-native';
import { useQuery } from '@tanstack/react-query';
import { insightsApi, subscriptionApi } from '../../utils/api';
import { formatCurrency } from '../../utils/formatters';
import { useRouter } from 'expo-router';

export default function InsightsScreen() {
  const router = useRouter();

  const { data: insights } = useQuery({
    queryKey: ['insights'],
    queryFn: async () => {
      const response = await insightsApi.getInsights();
      return response.data;
    },
  });

  const { data: subscriptionStatus } = useQuery({
    queryKey: ['subscription-status'],
    queryFn: async () => {
      const response = await subscriptionApi.getStatus();
      return response.data;
    },
  });

  const isPremium = subscriptionStatus?.is_premium;

  const getInsightIcon = (type: string) => {
    const icons: Record<string, string> = {
      overspending: '⚠️',
      savings_opportunity: '💰',
      subscription_tracking: '📱',
      budget_warning: '🚨',
      prediction: '📊',
    };
    return icons[type] || '💡';
  };

  const getInsightColor = (priority: number) => {
    if (priority >= 4) return '#FEF3C7'; // Yellow
    if (priority >= 3) return '#DBEAFE'; // Blue
    return '#F3F4F6'; // Gray
  };

  return (
    <ScrollView style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>AI Insights</Text>
        <Text style={styles.subtitle}>Personalized financial tips</Text>
      </View>

      {!isPremium && (
        <TouchableOpacity
          style={styles.upgradeCard}
          onPress={() => router.push('/paywall')}
        >
          <Text style={styles.upgradeTitle}>🚀 Unlock Premium Insights</Text>
          <Text style={styles.upgradeText}>
            Get advanced predictions, savings tips, and unlimited insights
          </Text>
        </TouchableOpacity>
      )}

      <View style={styles.content}>
        {insights?.map((insight: any) => (
          <View
            key={insight.id}
            style={[
              styles.insightCard,
              { backgroundColor: getInsightColor(insight.priority) },
            ]}
          >
            <View style={styles.insightHeader}>
              <Text style={styles.insightIcon}>{getInsightIcon(insight.type)}</Text>
              <Text style={styles.insightTitle}>{insight.title}</Text>
            </View>
            <Text style={styles.insightMessage}>{insight.message}</Text>
            {insight.amount && (
              <Text style={styles.insightAmount}>
                {formatCurrency(insight.amount)}
              </Text>
            )}
          </View>
        ))}

        {(!insights || insights.length === 0) && (
          <View style={styles.empty}>
            <Text style={styles.emptyIcon}>🤖</Text>
            <Text style={styles.emptyText}>No insights yet</Text>
            <Text style={styles.emptySubtext}>
              Add transactions to get personalized insights
            </Text>
          </View>
        )}
      </View>

      {isPremium && (
        <View style={styles.premiumSection}>
          <Text style={styles.sectionTitle}>Premium Features</Text>

          <TouchableOpacity style={styles.featureCard}>
            <Text style={styles.featureIcon}>📈</Text>
            <View style={styles.featureContent}>
              <Text style={styles.featureTitle}>Cash Flow Prediction</Text>
              <Text style={styles.featureSubtitle}>
                See your predicted balance for next month
              </Text>
            </View>
          </TouchableOpacity>

          <TouchableOpacity style={styles.featureCard}>
            <Text style={styles.featureIcon}>💡</Text>
            <View style={styles.featureContent}>
              <Text style={styles.featureTitle}>Savings Tips</Text>
              <Text style={styles.featureSubtitle}>
                Get personalized ways to save money
              </Text>
            </View>
          </TouchableOpacity>

          <TouchableOpacity style={styles.featureCard}>
            <Text style={styles.featureIcon}>🔁</Text>
            <View style={styles.featureContent}>
              <Text style={styles.featureTitle}>Recurring Transactions</Text>
              <Text style={styles.featureSubtitle}>
                Track subscriptions and bills
              </Text>
            </View>
          </TouchableOpacity>
        </View>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  header: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    paddingTop: 60,
  },
  title: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#1F2937',
  },
  subtitle: {
    fontSize: 14,
    color: '#6B7280',
    marginTop: 4,
  },
  upgradeCard: {
    backgroundColor: '#6366F1',
    margin: 20,
    padding: 20,
    borderRadius: 16,
  },
  upgradeTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#FFFFFF',
    marginBottom: 8,
  },
  upgradeText: {
    fontSize: 14,
    color: '#E0E7FF',
  },
  content: {
    padding: 20,
    paddingTop: 0,
  },
  insightCard: {
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  insightHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
  },
  insightIcon: {
    fontSize: 24,
    marginRight: 12,
  },
  insightTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1F2937',
    flex: 1,
  },
  insightMessage: {
    fontSize: 14,
    color: '#374151',
    lineHeight: 20,
  },
  insightAmount: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1F2937',
    marginTop: 8,
  },
  empty: {
    alignItems: 'center',
    padding: 40,
  },
  emptyIcon: {
    fontSize: 48,
    marginBottom: 16,
  },
  emptyText: {
    fontSize: 18,
    fontWeight: '600',
    color: '#6B7280',
  },
  emptySubtext: {
    fontSize: 14,
    color: '#9CA3AF',
    marginTop: 8,
  },
  premiumSection: {
    padding: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1F2937',
    marginBottom: 12,
  },
  featureCard: {
    backgroundColor: '#FFFFFF',
    flexDirection: 'row',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    alignItems: 'center',
  },
  featureIcon: {
    fontSize: 32,
    marginRight: 16,
  },
  featureContent: {
    flex: 1,
  },
  featureTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1F2937',
  },
  featureSubtitle: {
    fontSize: 14,
    color: '#6B7280',
    marginTop: 2,
  },
});
