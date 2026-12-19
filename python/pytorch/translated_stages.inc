#include <stddef.h>
#include <stdint.h>
constexpr size_t _rt_CT = 8;
constexpr size_t _rt_D = 4;
constexpr size_t _rt_V = 256;
__device__ __forceinline__ double _rt_hexp(double _rt_x) {
double _rt_s = (_rt_x / 16.0);
double _rt_y = 1.0;
double _rt_k = 1.0;
for(size_t _rt_i=1, _rt_end78=21; _rt_i<_rt_end78; ++_rt_i) {
_rt_k *= (_rt_s / static_cast<double>(_rt_i));
_rt_y += _rt_k;
}
for(size_t _rt_i=0, _rt_end90=4; _rt_i<_rt_end90; ++_rt_i) {
_rt_y *= _rt_y;
}
return _rt_y;
}
__device__ __forceinline__ double _rt_hln(double _rt_x) {
double _rt_r = _rt_x;
double _rt_shift = 0.0;
while ((_rt_r > 2.0)) {
_rt_r *= 0.5;
_rt_shift += 0.6931471805599453;
}
double _rt_z = ((_rt_r - 1.0) / (_rt_r + 1.0));
double _rt_p = _rt_z;
double _rt_s = 0.0;
for(size_t _rt_j=0, _rt_end197=16; _rt_j<_rt_end197; ++_rt_j) {
_rt_s += (_rt_p / static_cast<double>(((2 * _rt_j) + 1)));
_rt_p *= (_rt_z * _rt_z);
}
return (_rt_shift + (2.0 * _rt_s));
}
__device__ __forceinline__ void _rt_logit(size_t _rt_p, const double *_rt_h, const double *_rt_w, double *_rt_l) {
size_t _rt_t = (_rt_p / _rt_V);
size_t _rt_j = (_rt_p % _rt_V);
double _rt_z = 0.0;
for(size_t _rt_i=0, _rt_end290=_rt_D; _rt_i<_rt_end290; ++_rt_i) {
_rt_z += (_rt_h[((_rt_t * _rt_D) + _rt_i)] * _rt_w[((_rt_i * _rt_V) + _rt_j)]);
}
_rt_l[_rt_p] = _rt_z;
}
__device__ __forceinline__ void _rt_row_peak(size_t _rt_t, const double *_rt_l, size_t *_rt_top) {
size_t _rt_best = 0;
for(size_t _rt_j=1, _rt_end362=_rt_V; _rt_j<_rt_end362; ++_rt_j) {
if ((_rt_l[((_rt_t * _rt_V) + _rt_j)] > _rt_l[((_rt_t * _rt_V) + _rt_best)])) {
_rt_best = _rt_j;
}
}
_rt_top[_rt_t] = _rt_best;
}
__device__ __forceinline__ void _rt_row_exp(size_t _rt_p, const double *_rt_l, const size_t *_rt_top, double *_rt_e) {
size_t _rt_t = (_rt_p / _rt_V);
_rt_e[_rt_p] = _rt_hexp((_rt_l[_rt_p] - _rt_l[((_rt_t * _rt_V) + _rt_top[_rt_t])]));
}
__device__ __forceinline__ void _rt_row_norm(size_t _rt_t, const double *_rt_l, const double *_rt_e, const size_t *_rt_top, const uint8_t *_rt_y, double *_rt_inv, double *_rt_loss, double *_rt_hit) {
double _rt_z = 0.0;
for(size_t _rt_j=0, _rt_end524=_rt_V; _rt_j<_rt_end524; ++_rt_j) {
_rt_z += _rt_e[((_rt_t * _rt_V) + _rt_j)];
}
size_t _rt_goal = static_cast<size_t>(_rt_y[_rt_t]);
_rt_loss[_rt_t] = (_rt_hln(_rt_z) - (_rt_l[((_rt_t * _rt_V) + _rt_goal)] - _rt_l[((_rt_t * _rt_V) + _rt_top[_rt_t])]));
_rt_inv[_rt_t] = (1.0 / _rt_z);
_rt_hit[_rt_t] = 0.0;
if ((_rt_top[_rt_t] == _rt_goal)) {
_rt_hit[_rt_t] = 1.0;
}
}
__device__ __forceinline__ double _rt_grad(size_t _rt_p, const double *_rt_e, const double *_rt_inv, const uint8_t *_rt_y) {
size_t _rt_t = (_rt_p / _rt_V);
double _rt_target = 0.0;
if (((_rt_p % _rt_V) == static_cast<size_t>(_rt_y[_rt_t]))) {
_rt_target = 1.0;
}
return (((_rt_e[_rt_p] * _rt_inv[_rt_t]) - _rt_target) * (1.0 / static_cast<double>(_rt_CT)));
}
__device__ __forceinline__ void _rt_g_weight(size_t _rt_p, const double *_rt_h, const uint8_t *_rt_y, const double *_rt_e, const double *_rt_inv, double *_rt_dw) {
size_t _rt_j = (_rt_p % _rt_V);
size_t _rt_i = (_rt_p / _rt_V);
double _rt_sum = 0.0;
for(size_t _rt_t=0, _rt_end800=_rt_CT; _rt_t<_rt_end800; ++_rt_t) {
_rt_sum += (_rt_grad(((_rt_t * _rt_V) + _rt_j), _rt_e, _rt_inv, _rt_y) * _rt_h[((_rt_t * _rt_D) + _rt_i)]);
}
_rt_dw[_rt_p] = _rt_sum;
}
__device__ __forceinline__ void _rt_g_hidden(size_t _rt_p, const double *_rt_w, const uint8_t *_rt_y, const double *_rt_e, const double *_rt_inv, double *_rt_dh) {
size_t _rt_t = (_rt_p / _rt_D);
size_t _rt_i = (_rt_p % _rt_D);
double _rt_sum = 0.0;
for(size_t _rt_j=0, _rt_end913=_rt_V; _rt_j<_rt_end913; ++_rt_j) {
_rt_sum += (_rt_grad(((_rt_t * _rt_V) + _rt_j), _rt_e, _rt_inv, _rt_y) * _rt_w[((_rt_i * _rt_V) + _rt_j)]);
}
_rt_dh[_rt_p] = _rt_sum;
}
__device__ __forceinline__ void _rt_stats(const double *_rt_loss, const double *_rt_hit, double *_rt_s) {
double _rt_a = 0.0;
double _rt_b = 0.0;
for(size_t _rt_t=0, _rt_end986=_rt_CT; _rt_t<_rt_end986; ++_rt_t) {
_rt_a += _rt_loss[_rt_t];
_rt_b += _rt_hit[_rt_t];
}
_rt_s[0] = (_rt_a / static_cast<double>(_rt_CT));
_rt_s[1] = _rt_b;
}
