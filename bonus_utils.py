"""Helpers for the bonus experiments (06 and 07 notebooks): Method 1 features from an image array, and the
Method 2 / Method 3 model definitions so that their saved checkpoints can be loaded again.

The code repeats the definitions in 02_method1_hog_color_svm.ipynb, 03_method2_small_cnn.ipynb and
04_method3_resnet18.ipynb exactly; only the feature function takes an array instead of a file path.

Source and AI disclosure: drafted with Claude (Anthropic, Claude Opus 5.5) and reviewed by Qiwen Xue.
"""
import numpy as np
import torch.nn as nn
from skimage.color import rgb2gray, rgb2hsv
from skimage.feature import hog, local_binary_pattern

# index ranges of each feature group inside the 1,828-dim Method 1 vector
GROUPS = {"HOG": slice(0, 1764), "LBP": slice(1764, 1774), "Colour (HSV+RGB)": slice(1774, 1828)}


def extract_features_array(rgb):
    """Method 1 features (HOG + LBP + colour) of one uint8 RGB image of shape (64, 64, 3)."""
    gray = rgb2gray(rgb)
    f_hog = hog(gray, orientations=9, pixels_per_cell=(8, 8), cells_per_block=(2, 2), block_norm="L2-Hys")
    lbp = local_binary_pattern((gray * 255).astype(np.uint8), P=8, R=1, method="uniform")
    f_lbp, _ = np.histogram(lbp, bins=10, range=(0, 10), density=True)
    hsv = rgb2hsv(rgb)
    f_hsv = np.concatenate([np.histogram(hsv[..., c], bins=16, range=(0, 1))[0] for c in range(3)])
    f_hsv = f_hsv / f_hsv.sum()
    f_rgb = np.concatenate([rgb.mean((0, 1)), rgb.std((0, 1))]) / 255.0
    return np.concatenate([f_hog, f_lbp, f_hsv, f_rgb]).astype(np.float32)


def conv_block(c_in, c_out):
    return nn.Sequential(
        nn.Conv2d(c_in, c_out, 3, padding=1, bias=False), nn.BatchNorm2d(c_out), nn.ReLU(inplace=True),
        nn.Conv2d(c_out, c_out, 3, padding=1, bias=False), nn.BatchNorm2d(c_out), nn.ReLU(inplace=True),
        nn.MaxPool2d(2))


class SmallCNN(nn.Module):
    """Method 2 network (same as in 03_method2_small_cnn.ipynb)."""
    def __init__(self, n_classes=10):
        super().__init__()
        self.features = nn.Sequential(conv_block(3, 32), conv_block(32, 64),
                                      conv_block(64, 128), conv_block(128, 256))
        self.head = nn.Sequential(nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(256, n_classes))

    def forward(self, x):
        return self.head(self.features(x))


def make_resnet(pretrained=True):
    """Method 3 network: torchvision ResNet-18 with a 10-class head."""
    from torchvision.models import resnet18, ResNet18_Weights
    m = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1 if pretrained else None)
    m.fc = nn.Linear(m.fc.in_features, 10)
    return m
