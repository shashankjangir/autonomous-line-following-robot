// ESP32-WROOM-32 v2 High-Speed Line Follower Firmware
// Hardware: 11-ch IR array via CD74HC4067 mux (ADC1), GA12-N20 1000 RPM w/ encoders, TB6612FNG/DRV8833.

#include <Arduino.h>
#include <Preferences.h>
#include "ModelWeights.h"

constexpr int NUM_SENSORS = 11;
constexpr float MAX_WHEEL_RAD_S = 104.72f; // 1000 RPM
constexpr float COUNTS_PER_REV = 700.0f;   // shortcut: calibrate exact CPR for your GA12-N20 encoder batch on hardware
constexpr float MIN_CAL_SPAN = 120.0f;     // 12-bit ADC (0..4095)
constexpr uint32_t LOOP_US = 10000;        // 100 Hz control loop
constexpr uint32_t LOST_TIMEOUT_MS = 800;

// CD74HC4067 Mux Pins (ADC1 GPIO 34 avoids Wi-Fi/ADC2 conflict)
constexpr int MUX_SIG = 34;
constexpr int MUX_S0 = 25, MUX_S1 = 26, MUX_S2 = 27, MUX_S3 = 14;

// Motor Driver Pins (TB6612FNG / 3.3V logic)
constexpr int PIN_STBY = 4;
constexpr int PIN_PWMA = 16, PIN_AIN1 = 17, PIN_AIN2 = 5;
constexpr int PIN_PWMB = 18, PIN_BIN1 = 19, PIN_BIN2 = 21;

// Quadrature Encoder Pins (input-capable GPIOs)
constexpr int ENC_L_A = 32, ENC_L_B = 33;
constexpr int ENC_R_A = 35, ENC_R_B = 36;

constexpr float SENSOR_WEIGHTS[NUM_SENSORS] = {
  1.0f, 0.8f, 0.6f, 0.4f, 0.2f, 0.0f, -0.2f, -0.4f, -0.6f, -0.8f, -1.0f
};

Preferences prefs;
volatile long encLCount = 0, encRCount = 0;

float calBg[NUM_SENSORS] = {0};
float calLine[NUM_SENSORS] = {0};
float calAmb[NUM_SENSORS] = {0};
bool calValid = false;

bool running = false;
bool adaptiveMode = true;
bool useMlSpeedCap = true;

float prevErr = 0.0f, errIntegral = 0.0f, filteredD = 0.0f;
bool hadLine = false;
uint32_t lostMs = 0;
float intL = 0.0f, intR = 0.0f;
float pwmOutL = 0.0f, pwmOutR = 0.0f;

static inline float clampf(float v, float lo, float hi) {
  return v < lo ? lo : (v > hi ? hi : v);
}

void IRAM_ATTR isrEncL() { encLCount += (digitalRead(ENC_L_B) ? -1 : 1); }
void IRAM_ATTR isrEncR() { encRCount += (digitalRead(ENC_R_B) ? 1 : -1); }

int readMuxChannel(int ch) {
  digitalWrite(MUX_S0, ch & 0x01);
  digitalWrite(MUX_S1, (ch >> 1) & 0x01);
  digitalWrite(MUX_S2, (ch >> 2) & 0x01);
  digitalWrite(MUX_S3, (ch >> 3) & 0x01);
  delayMicroseconds(5);
  return analogRead(MUX_SIG);
}

void setMotorPwm(int pwmPin, int in1, int in2, float cmd) {
  int mag = (int)clampf(fabsf(cmd), 0.0f, 255.0f);
  if (mag < 5) {
    digitalWrite(in1, LOW);
    digitalWrite(in2, LOW);
    ledcWrite(pwmPin, 0);
    return;
  }
  digitalWrite(in1, cmd >= 0.0f ? HIGH : LOW);
  digitalWrite(in2, cmd >= 0.0f ? LOW : HIGH);
  ledcWrite(pwmPin, mag);
}

void stopMotors() {
  pwmOutL = pwmOutR = intL = intR = 0.0f;
  setMotorPwm(PIN_PWMA, PIN_AIN1, PIN_AIN2, 0.0f);
  setMotorPwm(PIN_PWMB, PIN_BIN1, PIN_BIN2, 0.0f);
  digitalWrite(PIN_STBY, LOW);
}

void saveCalibration() {
  prefs.begin("lfv2", false);
  prefs.putBytes("bg", calBg, sizeof(calBg));
  prefs.putBytes("line", calLine, sizeof(calLine));
  prefs.putBool("valid", calValid);
  prefs.end();
}

void loadCalibration() {
  prefs.begin("lfv2", true);
  calValid = prefs.getBool("valid", false);
  if (calValid) {
    prefs.getBytes("bg", calBg, sizeof(calBg));
    prefs.getBytes("line", calLine, sizeof(calLine));
  }
  prefs.end();
}

void captureCalibration(float dst[NUM_SENSORS], const char* label) {
  running = false;
  stopMotors();
  float acc[NUM_SENSORS] = {0};
  constexpr int SAMPLES = 100;
  for (int s = 0; s < SAMPLES; ++s) {
    for (int i = 0; i < NUM_SENSORS; ++i) acc[i] += readMuxChannel(i);
    delay(15);
  }
  for (int i = 0; i < NUM_SENSORS; ++i) dst[i] = acc[i] / SAMPLES;
  calValid = true;
  for (int i = 0; i < NUM_SENSORS; ++i) {
    if (fabsf(calLine[i] - calBg[i]) < MIN_CAL_SPAN) calValid = false;
    calAmb[i] = 0.0f;
  }
  if (calValid) saveCalibration();
  Serial.printf("cal_%s done valid=%d\n", label, calValid ? 1 : 0);
}

void handleSerial() {
  while (Serial.available() > 0) {
    char c = (char)Serial.read();
    if (c == 'b') captureCalibration(calBg, "bg");
    else if (c == 'l') captureCalibration(calLine, "line");
    else if (c == 'r') {
      if (!calValid) {
        Serial.println(F("error=uncalibrated"));
        continue;
      }
      prevErr = errIntegral = filteredD = 0.0f;
      hadLine = false;
      lostMs = 0;
      digitalWrite(PIN_STBY, HIGH);
      running = true;
      Serial.println("state=run");
    } else if (c == 's') {
      running = false;
      stopMotors();
      Serial.println("state=stop");
    } else if (c == 'a') { adaptiveMode = true; Serial.println("mode=adaptive"); }
    else if (c == 'f') { adaptiveMode = false; Serial.println("mode=fixed"); }
    else if (c == 'm') { useMlSpeedCap = !useMlSpeedCap; Serial.printf("ml=%d\n", useMlSpeedCap); }
  }
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);

  pinMode(MUX_S0, OUTPUT); pinMode(MUX_S1, OUTPUT);
  pinMode(MUX_S2, OUTPUT); pinMode(MUX_S3, OUTPUT);
  pinMode(PIN_STBY, OUTPUT);
  pinMode(PIN_AIN1, OUTPUT); pinMode(PIN_AIN2, OUTPUT);
  pinMode(PIN_BIN1, OUTPUT); pinMode(PIN_BIN2, OUTPUT);
  pinMode(ENC_L_A, INPUT_PULLUP); pinMode(ENC_L_B, INPUT_PULLUP);
  pinMode(ENC_R_A, INPUT_PULLUP); pinMode(ENC_R_B, INPUT_PULLUP);

  attachInterrupt(digitalPinToInterrupt(ENC_L_A), isrEncL, RISING);
  attachInterrupt(digitalPinToInterrupt(ENC_R_A), isrEncR, RISING);

  // 20 kHz silent PWM on ESP32 Arduino Core 3.x
  ledcAttach(PIN_PWMA, 20000, 8);
  ledcAttach(PIN_PWMB, 20000, 8);

  stopMotors();
  loadCalibration();
  Serial.printf("ESP32 v2 ready. calValid=%d. Cmds: b,l,r,s,a,f,m\n", calValid ? 1 : 0);
}

void loop() {
  handleSerial();
  static uint32_t lastUs = micros();
  static long prevL = 0, prevR = 0;
  static int logTick = 0;

  uint32_t now = micros();
  if ((uint32_t)(now - lastUs) < LOOP_US) return;
  float dt = (now - lastUs) * 1e-6f;
  lastUs = now;

  if (!running || !calValid) return;

  float s[NUM_SENSORS];
  float total = 0.0f, maxS = 0.0f;
  for (int i = 0; i < NUM_SENSORS; ++i) {
    float raw = (float)readMuxChannel(i);
    float span = calLine[i] - calBg[i];
    float amb = adaptiveMode ? calAmb[i] : 0.0f;
    float rawNorm = (raw - calBg[i] - amb) / span;
    s[i] = clampf(rawNorm, 0.0f, 1.0f);
    if (adaptiveMode && rawNorm > -0.25f && rawNorm < 0.15f) {
      float lim = 0.15f * fabsf(span);
      calAmb[i] += 0.002f * (clampf(raw - calBg[i], -lim, lim) - calAmb[i]);
    }
    total += s[i];
    if (s[i] > maxS) maxS = s[i];
  }

  noInterrupts();
  long cL = encLCount, cR = encRCount;
  interrupts();
  float vLMeas = ((cL - prevL) / COUNTS_PER_REV) * 2.0f * PI / dt;
  float vRMeas = ((cR - prevR) / COUNTS_PER_REV) * 2.0f * PI / dt;
  prevL = cL; prevR = cR;

  float vLCmd = 0.0f, vRCmd = 0.0f;
  const char* state = "lost_stop";

  if (maxS > 0.35f && total > 1e-4f) {
    float err = 0.0f;
    for (int i = 0; i < NUM_SENSORS; ++i) err += SENSOR_WEIGHTS[i] * s[i];
    err /= total;

    if (!hadLine) { errIntegral = 0.0f; filteredD = 0.0f; prevErr = err; }
    errIntegral = clampf(errIntegral + err * dt, -0.25f, 0.25f);
    float rate = (err - prevErr) / dt;
    filteredD += 0.25f * (rate - filteredD);
    prevErr = err;
    lostMs = 0;
    hadLine = true;

    float scale = 1.0f;
    if (useMlSpeedCap) {
      float feat[ML_IN_DIM];
      for (int i = 0; i < NUM_SENSORS; ++i) feat[i] = s[i];
      feat[11] = err;
      feat[12] = clampf(filteredD / 10.0f, -1.0f, 1.0f);
      feat[13] = clampf(vLMeas / MAX_WHEEL_RAD_S, -1.0f, 1.0f);
      feat[14] = clampf(vRMeas / MAX_WHEEL_RAD_S, -1.0f, 1.0f);
      scale = mlPredictSpeedScale(feat);
    }

    float corr = 42.0f * err + 4.0f * errIntegral + 1.8f * filteredD;
    float base = fmaxf(22.0f, 85.0f * scale - 22.0f * fabsf(err));
    vLCmd = clampf(base - corr, -MAX_WHEEL_RAD_S, MAX_WHEEL_RAD_S);
    vRCmd = clampf(base + corr, -MAX_WHEEL_RAD_S, MAX_WHEEL_RAD_S);
    state = "track";
  } else if (hadLine && lostMs <= LOST_TIMEOUT_MS) {
    lostMs += (uint32_t)(dt * 1000.0f);
    float dir = prevErr >= 0.0f ? 1.0f : -1.0f;
    vLCmd = -24.0f * dir;
    vRCmd = 24.0f * dir;
    state = "search";
  } else {
    running = false;
    stopMotors();
    Serial.println("state=lost_stop");
    return;
  }

  // Inner wheel-speed PI + feedforward + slew limit to protect TB6612FNG/N20s
  constexpr float KFF = 2.1f, KP_W = 1.2f, KI_W = 6.0f, MAX_SLEW = 35.0f;
  float errL = vLCmd - vLMeas, errR = vRCmd - vRMeas;
  intL = clampf(intL + errL * dt, -20.0f, 20.0f);
  intR = clampf(intR + errR * dt, -20.0f, 20.0f);

  float targetPwmL = clampf(KFF * vLCmd + KP_W * errL + KI_W * intL, -255.0f, 255.0f);
  float targetPwmR = clampf(KFF * vRCmd + KP_W * errR + KI_W * intR, -255.0f, 255.0f);
  pwmOutL += clampf(targetPwmL - pwmOutL, -MAX_SLEW, MAX_SLEW);
  pwmOutR += clampf(targetPwmR - pwmOutR, -MAX_SLEW, MAX_SLEW);

  setMotorPwm(PIN_PWMA, PIN_AIN1, PIN_AIN2, pwmOutL);
  setMotorPwm(PIN_PWMB, PIN_BIN1, PIN_BIN2, pwmOutR);

  if (++logTick >= 10) {
    logTick = 0;
    Serial.printf("t=%lu,state=%s,err=%.3f,vL=%.1f,vR=%.1f\n", millis(), state, prevErr, vLMeas, vRMeas);
  }
}
