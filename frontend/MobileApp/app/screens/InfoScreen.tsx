import React, { useEffect, useMemo, useRef, useState } from 'react';
import { View, Text, TextInput, StyleSheet, FlatList, KeyboardAvoidingView, Platform, ScrollView, TouchableOpacity, Image, Animated, Easing, Alert } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { router } from 'expo-router';
import AnimatedIcon from '../components/AnimatedIcon';
import NextButton from '../components/NextButton';
import { colors } from '../theme/colors';
import { styles } from './InfoScreen.styles';

// Static gifts to display directly
const availableGifts: string[] = ['Porte-clés', 'Bloc-notes', 'Montre'];

export default function InfoScreen() {
  const [ticketNumber, setTicketNumber] = useState('');
  const [price, setPrice] = useState('');
  const [agentId, setAgentId] = useState('007');
  const [focused, setFocused] = useState<'ticket' | 'price' | null>(null);
  const [loading, setLoading] = useState(false);
  const ticketValid = useMemo(() => ticketNumber.trim().length >= 4, [ticketNumber]);

  const parsedPrice = useMemo(() => parseFloat(price) || 0, [price]);
  const priceValid = useMemo(() => parsedPrice > 7.5, [parsedPrice]);
  const nextDisabled = useMemo(() => !ticketNumber || !priceValid, [ticketNumber, priceValid]);

  const giftImages: Record<string, string> = {
    'Porte-clés': 'https://images.unsplash.com/photo-1603565816278-7e52d95e368b?q=80&w=800&auto=format&fit=crop',
    'Bloc-notes': 'https://images.unsplash.com/photo-1515378791036-0648a3ef77b2?q=80&w=800&auto=format&fit=crop',
    'Montre': 'https://images.unsplash.com/photo-1524805444758-089113d48a6d?q=80&w=800&auto=format&fit=crop',
  };

  // Commented code for fetching gifts and images based on range from backend
  /*
  const fetchGiftsAndImages = async (range: string) => {
    try {
      const response = await fetch(`https://api.example.com/gifts?range=${range}`);
      const data = await response.json();
      // Assuming data is { gifts: [{ name: 'Stylo', image: 'url' }, ...] }
      return data.gifts;
    } catch (error) {
      console.error('Error fetching gifts:', error);
      return [];
    }
  };

  useEffect(() => {
    if (range) {
      fetchGiftsAndImages(range).then(setAvailableGifts);
    }
  }, [range]);
  */

  const goNext = () => {
    router.push({
      pathname: '/screens/Quattro',
      params: { ticketNumber, agentId, price },
    });
  };

  // Animations
  const fade = useRef(new Animated.Value(0)).current;
  const slide = useRef(new Animated.Value(24)).current;
  const cardFade = useRef(new Animated.Value(0)).current;
  const cardSlide = useRef(new Animated.Value(24)).current;
  const ctaPulse = useRef(new Animated.Value(1)).current;
  const rotate = useRef(new Animated.Value(0)).current;
  const ctaShine = useRef(new Animated.Value(0)).current;
  const confetti = useRef(Array.from({ length: 10 }, () => ({
    x: new Animated.Value(Math.random() * 240 - 120),
    y: new Animated.Value(0),
    o: new Animated.Value(0),
    s: 12 + Math.random() * 12,
    e: ['✨', '⭐', '💫'][Math.floor(Math.random() * 3)],
    d: 600 + Math.random() * 600,
  }))).current;
  const giftAnimRef = useRef<Record<string, Animated.Value>>({}).current;
  const pressScaleRef = useRef<Record<string, Animated.Value>>({}).current;
  const ticketAnim = useRef(new Animated.Value(1)).current;

  const backRotate = useRef(new Animated.Value(0)).current;
  const ticketInputRef = useRef<TextInput | null>(null);
  const priceInputRef = useRef<TextInput | null>(null);

  useEffect(() => {
    Animated.stagger(120, [
      Animated.parallel([
        Animated.timing(fade, { toValue: 1, duration: 450, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
        Animated.timing(slide, { toValue: 0, duration: 450, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
      ]),
      Animated.parallel([
        Animated.timing(cardFade, { toValue: 1, duration: 500, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
        Animated.timing(cardSlide, { toValue: 0, duration: 500, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
      ]),
    ]).start();

    // rotate header icon (ticket)
    Animated.loop(
      Animated.timing(rotate, { toValue: 1, duration: 6000, easing: Easing.linear, useNativeDriver: true })
    ).start();

    // CTA shine loop
    Animated.loop(
      Animated.sequence([
        Animated.timing(ctaShine, { toValue: 1, duration: 1600, easing: Easing.linear, useNativeDriver: true }),
        Animated.timing(ctaShine, { toValue: 0, duration: 0, useNativeDriver: true }),
      ])
    ).start();
  }, []);

  useEffect(() => {
    ctaPulse.stopAnimation();
    ctaPulse.setValue(1);
    if (!nextDisabled) {
      Animated.loop(
        Animated.sequence([
          Animated.timing(ctaPulse, { toValue: 1.04, duration: 700, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
          Animated.timing(ctaPulse, { toValue: 1.0, duration: 700, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
        ])
      ).start();
    }
  }, [nextDisabled]);



  // Stagger gift animations when list changes
  useEffect(() => {
    const seq: Animated.CompositeAnimation[] = [];
    availableGifts.forEach((g, idx) => {
      if (!giftAnimRef[g]) giftAnimRef[g] = new Animated.Value(0);
      if (!pressScaleRef[g]) pressScaleRef[g] = new Animated.Value(1);
      giftAnimRef[g].setValue(0);
      seq.push(Animated.timing(giftAnimRef[g], { toValue: 1, duration: 350, delay: idx * 80, easing: Easing.out(Easing.cubic), useNativeDriver: true }));
    });
    if (seq.length) Animated.stagger(60, seq).start();
  }, [giftAnimRef]);

  // Confetti burst when form becomes valid
  const prevValidRef = useRef(false);
  useEffect(() => {
    const now = !nextDisabled;
    if (now && !prevValidRef.current) {
      confetti.forEach(({ x, y, o, d }) => {
        x.setValue(Math.random() * 240 - 120);
        y.setValue(0);
        o.setValue(0);
        Animated.parallel([
          Animated.timing(y, { toValue: -140 - Math.random() * 60, duration: d, easing: Easing.out(Easing.quad), useNativeDriver: true }),
          Animated.timing(o, { toValue: 1, duration: 150, useNativeDriver: true }),
          Animated.timing(o, { toValue: 0, duration: 250, delay: d - 200, useNativeDriver: true }),
        ]).start();
      });
    }
    prevValidRef.current = now;
  }, [nextDisabled, confetti]);

  // Animate ticket input on change (digital pop)
  useEffect(() => {
    ticketAnim.stopAnimation();
    ticketAnim.setValue(0.94);
    Animated.spring(ticketAnim, { toValue: 1, useNativeDriver: true, speed: 18, bounciness: 8 }).start();
  }, [ticketNumber]);



  return (
    <KeyboardAvoidingView style={styles.container} behavior={Platform.select({ ios: 'padding', android: undefined })}>
      <LinearGradient colors={["#0EA5E9", "#0EA5E9", "#10B981", "#0B1220"]} start={{ x: 0.2, y: 0 }} end={{ x: 0.8, y: 1 }} style={StyleSheet.absoluteFillObject} />
      <ScrollView keyboardShouldPersistTaps="always" style={{ flex: 1 }} contentContainerStyle={{ padding: 20, paddingBottom: 180, width: '100%' }}>
        <View pointerEvents="none" style={styles.bgDecorWrap}>
          <View style={[styles.bgBubble, { top: -40, right: -30, backgroundColor: '#DBEAFE' }]} />
          <View style={[styles.bgBubble, { bottom: -20, left: -30, backgroundColor: '#FDE68A' }]} />
        </View>
        <Animated.View style={[styles.headerBar, { opacity: fade, transform: [{ translateY: slide }] }] }>
          <View style={{ flex: 1 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, marginBottom: 6 }}>

              <Animated.View style={{ transform: [{ rotate: rotate.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] }) }] }}>
                <AnimatedIcon emoji="🎟️" size={26} variant="pulse" />
              </Animated.View>
              <Text style={styles.brand}>QUATRO LOTO</Text>
            </View>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
              <Animated.View style={{ transform: [{ rotate: rotate.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] }) }] }}>
                <AnimatedIcon emoji="🎟️" size={40} variant="pulse" />
              </Animated.View>
              <View>
                <Text style={styles.title}>Entrée du Ticket 🎟️</Text>
              </View>
            </View>
          </View>
        </Animated.View>

        {/* Progress */}
        {/* <View style={styles.progressWrapTop}>
          <Text style={styles.progressStep}>Étape 1/2 · Entrer le ticket</Text>
          <View style={styles.progressBarBg}>
            <View style={[styles.progressBarFill, { width: ticketValid && priceValid ? '100%' : ticketValid ? '50%' : '0%' }]} />
          </View>
        </View> */}


      <Animated.View style={[styles.card, { opacity: cardFade, transform: [{ translateY: cardSlide }] }] }>
        <View style={styles.formBlock}>
          <View style={styles.formHeaderRow}>
            <Text style={styles.label}>Numéro du ticket</Text>
          </View>
          <Animated.View style={[styles.inputRow, focused === 'ticket' ? styles.inputRowFocused : undefined, { transform: [{ scale: ticketAnim }], borderColor: ticketValid ? '#10B981' : (focused === 'ticket' ? colors.primaryBlue : '#E5E7EB') }]}>
            <Text style={styles.inputIcon}>🎫</Text>
            <TextInput
              ref={ticketInputRef}
              value={ticketNumber}
              onChangeText={setTicketNumber}
              keyboardType="numeric"
              placeholder="Ex: 123456"
              placeholderTextColor={colors.textLight}
              style={styles.input}
              returnKeyType="next"
              onSubmitEditing={() => priceInputRef.current?.focus()}
              blurOnSubmit={false}
              maxLength={10}
              onFocus={() => setFocused('ticket')}
              onBlur={() => setFocused((f) => (f === 'ticket' ? null : f))}
            />
          </Animated.View>
          <Animated.View style={{ opacity: ticketValid ? 1 : 0, transform: [{ translateY: ticketValid ? 0 : -6 }], marginTop: 6 }}>
            <Text style={{ color: '#10B981', fontWeight: '700' }}>✅ Numéro valide</Text>
          </Animated.View>
          <View style={styles.divider} />
          <View style={styles.formHeaderRow}>
            <Text style={[styles.label, { marginTop: 0 }]}>Prix du ticket</Text>
            <Text style={styles.hintText}>Min 7,5 MAD</Text>
          </View>
          <Animated.View style={[styles.inputRow, focused === 'price' ? styles.inputRowFocused : undefined, { borderColor: priceValid ? '#10B981' : (focused === 'price' ? colors.primaryBlue : '#E5E7EB') }]}>
            <Text style={styles.inputIcon}>💵</Text>
            <TextInput
              ref={priceInputRef}
              value={price}
              onChangeText={setPrice}
              keyboardType="numeric"
              placeholder="Ex: 50"
              placeholderTextColor={colors.textLight}
              style={styles.input}
              returnKeyType="done"
              onFocus={() => setFocused('price')}
              onBlur={() => setFocused((f) => (f === 'price' ? null : f))}
            />
          </Animated.View>
          </View>
          <View style={{ height: 6 }} />
          <View style={styles.validationRow}>
            <Text style={[styles.helper, { color: price.length === 0 ? colors.textLight : priceValid ? colors.green : '#EF4444' }]}>
              {price.length === 0 ? 'Entrez un prix supérieur à 7.5' : priceValid ? 'Prix valide' : 'Prix invalide'}
            </Text>
          </View>
          {!priceValid && price.length > 0 && (
            <Text style={styles.helper}>Le prix doit être supérieur à 7.5.</Text>
          )}
          </Animated.View>

          <Text style={[styles.sectionTitle, { marginTop: 20 }]}>Cadeaux disponibles 🎁</Text>
          <Text style={[styles.helper, { marginTop: 2 }]}>Choisissez votre cadeau selon le prix du ticket</Text>
          <FlatList
            data={availableGifts}
            keyExtractor={(item) => item}
            numColumns={2}
            scrollEnabled={false}
            renderItem={({ item, index }) => {
              const isLeft = index % 2 === 0;
              return (
                <View style={{ width: '48%', marginRight: isLeft ? '4%' : 0, marginBottom: 16 }}>
                  <TouchableOpacity
                    activeOpacity={0.92}
                    accessibilityRole="button"
                    accessibilityLabel={`Cadeau ${item}`}
                    onPressIn={() => {
                      const v = pressScaleRef[item];
                      if (v) Animated.timing(v, { toValue: 0.96, duration: 90, easing: Easing.out(Easing.quad), useNativeDriver: true }).start();
                    }}
                    onPressOut={() => {
                      const v = pressScaleRef[item];
                      if (v) Animated.spring(v, { toValue: 1, useNativeDriver: true, speed: 14, bounciness: 6 }).start();
                    }}
                  >
                    <Animated.View style={[
                      styles.giftCardLarge,
                      {
                        opacity: giftAnimRef[item] || 1,
                        transform: [
                          { translateY: (giftAnimRef[item]?.interpolate({ inputRange: [0,1], outputRange: [12, 0] }) as any) || 0 },
                          { scale: pressScaleRef[item] || 1 },
                        ],
                      },
                    ] }>
                      <Image source={{ uri: giftImages[item] || 'https://images.unsplash.com/photo-1519682337058-a94d519337bc?q=80&w=800&auto=format&fit=crop' }} style={[styles.giftImage, { width: '100%', height: 120, borderRadius: 8 }]} />
                      <Text style={styles.giftCardText}>{item}</Text>
                    </Animated.View>
                  </TouchableOpacity>
                </View>
              );
            }}
            style={{ marginTop: 12 }}
          />

        {/* CTA moved to sticky footer */}

        {/* Confetti emoji burst */}
        <View pointerEvents="none" style={{ position: 'absolute', left: 0, right: 0, bottom: 140, alignItems: 'center' }}>
          {confetti.map((c, i) => (
            <Animated.Text key={`cf-${i}`} style={{ position: 'absolute', transform: [{ translateX: c.x }, { translateY: c.y }], opacity: c.o, fontSize: c.s }}>{c.e}</Animated.Text>
          ))}
        </View>

        {/* Footer help */}
        <View style={styles.footerInline}>
          <Text style={styles.footerText}>© 2025 Quatro Loto</Text>
          <Text onPress={() => Alert.alert('Aide', 'Saisissez un numéro de ticket et entrez un prix supérieur à 7.5 pour continuer.')} style={styles.footerHelp}>?</Text>
        </View>
        <View style={{ height: 24 }} />
      </ScrollView>
      {/* Sticky CTA footer */}
      <View style={styles.footer}>
        <Animated.View style={{ opacity: nextDisabled ? 0.6 : 1, transform: [{ scale: ctaPulse }] }}>
          <View style={{ position: 'relative', marginHorizontal: 16 }}>
            <Animated.View pointerEvents="none" style={{ position: 'absolute', left: 0, right: 0, top: -6, bottom: -6, borderRadius: 18, opacity: ctaShine.interpolate({ inputRange: [0, 0.3, 0.6, 1], outputRange: [0, 0.6, 0.6, 0] }), shadowColor: '#6EE7B7', shadowOpacity: 0.8, shadowRadius: 18, shadowOffset: { width: 0, height: 0 } }} />
            <LinearGradient colors={["#1976D2", "#2BD2A4"]} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={{ borderRadius: 40 }}>
              <NextButton
                title={loading ? 'Chargement…' : 'Continuer ➡️'}
                onPress={nextDisabled || loading ? undefined : () => { setLoading(true); setTimeout(() => { setLoading(false); goNext(); }, 800); }}
                style={{ borderRadius: 40,}}
                color={'blue'}
              />
            </LinearGradient>
          </View>
        </Animated.View>
      </View>
    </KeyboardAvoidingView>
  );
}