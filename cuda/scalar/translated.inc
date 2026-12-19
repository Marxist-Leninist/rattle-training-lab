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
__device__ __forceinline__ void _rt_output_head(const double *_rt_h, const double *_rt_w, const uint8_t *_rt_y, double *_rt_dh, double *_rt_dw, double *_rt_stat) {
_rt_stat[0] = 0.0;
_rt_stat[1] = 0.0;
for(size_t _rt_i=0, _rt_end286=(_rt_CT * _rt_D); _rt_i<_rt_end286; ++_rt_i) {
_rt_dh[_rt_i] = 0.0;
}
for(size_t _rt_i=0, _rt_end303=(_rt_D * _rt_V); _rt_i<_rt_end303; ++_rt_i) {
_rt_dw[_rt_i] = 0.0;
}
for(size_t _rt_t=0, _rt_end615=_rt_CT; _rt_t<_rt_end615; ++_rt_t) {
double _rt_a[_rt_V] = {};
double _rt_m[_rt_V] = {};
double _rt_z = 0.0;
size_t _rt_top = 0;
size_t _rt_yt = static_cast<size_t>(_rt_y[_rt_t]);
for(size_t _rt_j=0, _rt_end434=_rt_V; _rt_j<_rt_end434; ++_rt_j) {
double _rt_s = 0.0;
for(size_t _rt_i=0, _rt_end413=_rt_D; _rt_i<_rt_end413; ++_rt_i) {
_rt_s += (_rt_h[((_rt_t * _rt_D) + _rt_i)] * _rt_w[((_rt_i * _rt_V) + _rt_j)]);
}
_rt_a[_rt_j] = _rt_s;
if ((_rt_s > _rt_a[_rt_top])) {
_rt_top = _rt_j;
}
}
if ((_rt_top == _rt_yt)) {
_rt_stat[1] += 1.0;
}
for(size_t _rt_j=0, _rt_end480=_rt_V; _rt_j<_rt_end480; ++_rt_j) {
_rt_m[_rt_j] = _rt_hexp((_rt_a[_rt_j] - _rt_a[_rt_top]));
_rt_z += _rt_m[_rt_j];
}
_rt_stat[0] += (_rt_hln(_rt_z) - (_rt_a[_rt_yt] - _rt_a[_rt_top]));
double _rt_inv = (1.0 / _rt_z);
for(size_t _rt_j=0, _rt_end614=_rt_V; _rt_j<_rt_end614; ++_rt_j) {
double _rt_target = 0.0;
if ((_rt_j == _rt_yt)) {
_rt_target = 1.0;
}
double _rt_d = (((_rt_m[_rt_j] * _rt_inv) - _rt_target) * (1.0 / static_cast<double>(_rt_CT)));
for(size_t _rt_i=0, _rt_end613=_rt_D; _rt_i<_rt_end613; ++_rt_i) {
size_t _rt_k = ((_rt_i * _rt_V) + _rt_j);
_rt_dw[_rt_k] += (_rt_d * _rt_h[((_rt_t * _rt_D) + _rt_i)]);
_rt_dh[((_rt_t * _rt_D) + _rt_i)] += (_rt_d * _rt_w[_rt_k]);
}
}
}
_rt_stat[0] /= static_cast<double>(_rt_CT);
}
