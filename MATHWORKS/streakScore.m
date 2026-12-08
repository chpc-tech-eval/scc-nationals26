% streakScore(sizeM, rangeKm, el)
% DO NOT MODIFY. You must use this function to score satellite brightness.
% This function can be used as a black box that returns how badly a satellite would streak across the image, from 0 to 1
% (higher = brighter streak). Weighted sum of features scaled to [0,1].
%
% Inputs:  scalars, or column vectors of equal length (one row per satellite)
% Output:  score, same size as the inputs
function score = streakScore(sizeM, rangeKm, el)
f_size  = min(1, sizeM / 10);               % bigger satellite => brighter
f_range = 1 - min(1, rangeKm / 2000);       % closer => brighter
f_elev  = el / 90;                          % higher in the sky => brighter
w = [0.5, 0.3, 0.2];
score = w(1)*f_size + w(2)*f_range + w(3)*f_elev;
end
