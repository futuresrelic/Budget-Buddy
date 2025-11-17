import { useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
} from 'react-native';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useAuthStore } from '../../state/authStore';
import { transactionsApi, plaidApi, insightsApi } from '../../utils/api';
import { formatCurrency } from '../../utils/formatters';
import { useRouter } from 'expo-router';

export default function HomeScreen() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const user = useAuthStore((state) => state.user);

  // Fetch user profile
  const { data: userData } = useQuery({
    queryKey: ['user'],
    queryFn: async () => {
      const response = await authApi.getMe();
      return response.data;
    },
  });

  // Fetch accounts
  const { data: accountsData, refetch: refetchAccounts } = useQuery({
    queryKey: ['accounts'],
    queryFn: async () => {
      const response = await plaidApi.getAccounts();
      return response.data;
    },
  });

  // Fetch summary
  const { data: summaryData, isRefreshing, refetch: refetchSummary } = useQuery({
    queryKey: ['summary'],
    queryFn: async () => {
      const response = await transactionsApi.getSummary();
      return response.data;
    },
  });

  // Fetch insights
  const { data: insightsData } = useQuery({
    queryKey: ['insights'],
    queryFn: async () => {
      const response = await insightsApi.getInsights();
      return response.data;
    },
  });

  const handleRefresh = () => {
    queryClient.invalidateQueries({ queryKey: ['accounts'] });
    queryClient.invalidateQueries({ queryKey: ['summary'] });
    queryClient.invalidateQueries({ queryKey: ['insights'] });
  };

  const totalBalance = accountsData?.reduce(
    (sum: number, acc: any) => sum + acc.current_balance,
    0
  ) || 0;

  const topInsight = insightsData?.[0];

  return (
    <ScrollView
      style={styles.container}
      refreshControl={
        <RefreshControl refreshing={isRefreshing} onRefresh={handleRefresh} />
      }
    >
      {/* Header */}
      <View style={styles.header}>
        <View>
          <Text style={styles.greeting}>Hello, {user?.full_name?.split(' ')[0] || 'there'}!</Text>
          <Text style={styles.date}>
            {new Date().toLocaleDateString('en-US', {
              weekday: 'long',
              month: 'long',
              day: 'numeric',
            })}
          </Text>
        </View>
      </View>

      {/* Balance Card */}
      <View style={styles.balanceCard}>
        <Text style={styles.balanceLabel}>Total Balance</Text>
        <Text style={styles.balanceAmount}>{formatCurrency(totalBalance)}</Text>
        <View style={styles.balanceFooter}>
          <View style={styles.balanceItem}>
            <Text style={styles.balanceItemLabel}>Income</Text>
            <Text style={[styles.balanceItemValue, { color: '#10B981' }]}>
              {formatCurrency(summaryData?.total_income || 0)}
            </Text>
          </View>
          <View style={styles.balanceItem}>
            <Text style={styles.balanceItemLabel}>Expenses</Text>
            <Text style={[styles.balanceItemValue, { color: '#EF4444' }]}>
              {formatCurrency(summaryData?.total_expenses || 0)}
            </Text>
          </View>
        </View>
      </View>

      {/* Accounts */}
      {accountsData && accountsData.length > 0 ? (
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Accounts</Text>
          {accountsData.map((account: any) => (
            <View key={account.id} style={styles.accountCard}>
              <View>
                <Text style={styles.accountName}>{account.name}</Text>
                <Text style={styles.accountType}>
                  {account.type} •••• {account.mask}
                </Text>
              </View>
              <Text style={styles.accountBalance}>
                {formatCurrency(account.current_balance)}
              </Text>
            </View>
          ))}
        </View>
      ) : (
        <View style={styles.section}>
          <TouchableOpacity
            style={styles.linkBankButton}
            onPress={() => router.push('/link-bank')}
          >
            <Text style={styles.linkBankText}>+ Link Bank Account</Text>
          </TouchableOpacity>
        </View>
      )}

      {/* Top Insight */}
      {topInsight && (
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>AI Insight</Text>
          <View style={styles.insightCard}>
            <Text style={styles.insightTitle}>{topInsight.title}</Text>
            <Text style={styles.insightMessage}>{topInsight.message}</Text>
            <TouchableOpacity
              style={styles.insightButton}
              onPress={() => router.push('/(tabs)/insights')}
            >
              <Text style={styles.insightButtonText}>View All Insights</Text>
            </TouchableOpacity>
          </View>
        </View>
      )}

      {/* Quick Stats */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>This Month</Text>
        <View style={styles.statsGrid}>
          <View style={styles.statCard}>
            <Text style={styles.statValue}>{summaryData?.transaction_count || 0}</Text>
            <Text style={styles.statLabel}>Transactions</Text>
          </View>
          <View style={styles.statCard}>
            <Text style={[styles.statValue, { color: '#EF4444' }]}>
              {summaryData?.vs_previous_month_pct > 0 ? '+' : ''}
              {summaryData?.vs_previous_month_pct?.toFixed(1) || 0}%
            </Text>
            <Text style={styles.statLabel}>vs Last Month</Text>
          </View>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#F9FAFB',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    paddingTop: 60,
    backgroundColor: '#FFFFFF',
  },
  greeting: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1F2937',
  },
  date: {
    fontSize: 14,
    color: '#6B7280',
    marginTop: 4,
  },
  balanceCard: {
    backgroundColor: '#6366F1',
    margin: 20,
    padding: 24,
    borderRadius: 16,
  },
  balanceLabel: {
    fontSize: 14,
    color: '#E0E7FF',
    marginBottom: 8,
  },
  balanceAmount: {
    fontSize: 36,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 20,
  },
  balanceFooter: {
    flexDirection: 'row',
    justifyContent: 'space-around',
  },
  balanceItem: {
    alignItems: 'center',
  },
  balanceItemLabel: {
    fontSize: 12,
    color: '#E0E7FF',
    marginBottom: 4,
  },
  balanceItemValue: {
    fontSize: 18,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  section: {
    padding: 20,
    paddingTop: 0,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1F2937',
    marginBottom: 12,
  },
  accountCard: {
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  accountName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#1F2937',
  },
  accountType: {
    fontSize: 14,
    color: '#6B7280',
    marginTop: 4,
  },
  accountBalance: {
    fontSize: 18,
    fontWeight: '600',
    color: '#1F2937',
  },
  linkBankButton: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    borderRadius: 12,
    alignItems: 'center',
    borderWidth: 2,
    borderColor: '#6366F1',
    borderStyle: 'dashed',
  },
  linkBankText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#6366F1',
  },
  insightCard: {
    backgroundColor: '#FEF3C7',
    padding: 16,
    borderRadius: 12,
  },
  insightTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#92400E',
    marginBottom: 8,
  },
  insightMessage: {
    fontSize: 14,
    color: '#78350F',
    marginBottom: 12,
  },
  insightButton: {
    alignSelf: 'flex-start',
  },
  insightButtonText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#D97706',
  },
  statsGrid: {
    flexDirection: 'row',
    gap: 12,
  },
  statCard: {
    flex: 1,
    backgroundColor: '#FFFFFF',
    padding: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  statValue: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#1F2937',
    marginBottom: 4,
  },
  statLabel: {
    fontSize: 12,
    color: '#6B7280',
  },
});
