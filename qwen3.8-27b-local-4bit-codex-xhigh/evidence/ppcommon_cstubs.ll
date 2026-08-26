; ModuleID = 'cinterop-PPCommon/default/targets/ios_arm64/native/cstubs.bc'
source_filename = "-"
target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128-Fn32"
target triple = "arm64-apple-ios12.0.0"

%struct.SimpleResult_t = type { i32, i32, ptr, %struct.PPResultAudioTimeline_t, i32 }
%struct.PPResultAudioTimeline_t = type { i32, i32, i64, ptr, i8, i8 }
%struct.PPResult_t = type { i32, %union.anon }
%union.anon = type { %struct.GSAllSensorCalibrations_t }
%struct.GSAllSensorCalibrations_t = type { %struct.GSAllSensorCalibrationValueFlags_t, %struct.GSCalibrationParametersWithUncertainty_t, %struct.GSCalibrationParametersWithUncertainty_t, %struct.GSCalibrationParametersWithUncertainty_t, %struct.GSCalibrationParameters_t_, %struct.GSCalibrationParameters_t_ }
%struct.GSAllSensorCalibrationValueFlags_t = type { i16, [2 x i8] }
%struct.GSCalibrationParametersWithUncertainty_t = type { %struct.GSCalibrationParameters_t_, %struct.GSCalibrationUncertainty_t }
%struct.GSCalibrationUncertainty_t = type { i32, %union.anon.0 }
%union.anon.0 = type { [36 x double] }
%struct.GSCalibrationParameters_t_ = type { [9 x double], [3 x double] }
%struct.PPParsedSerialNumber_t_ = type { i32, [13 x i8] }
%struct.PPParsedApplicationData_t = type { i32, ptr, i64 }
%struct.PPParsedStationaryDataHeader_t = type { i32, i32, i32, i32, i32 }
%struct.PPParsedStationaryDataSets_t = type { i32, i64, ptr }
%struct.PPRawSensorDataFingerprint_t = type { i64, i64, [16 x i8] }
%struct.PPStationaryDataSet_t = type { i32, ptr, i32 }
%struct.PPRingUser_t = type { [129 x i8] }
%struct.PPRingApplicationData_t = type { i32, i32, %struct.PPRingUser_t }

@"\01knifunptr_PPCommon0_GSParseRecordsInRawData" = local_unnamed_addr global ptr @PPCommon_GSParseRecordsInRawData_wrapper0, align 8
@"\01knifunptr_PPCommon1_GSGetSwingTimestampInSecondsFromSwingIMUData" = local_unnamed_addr global ptr @PPCommon_GSGetSwingTimestampInSecondsFromSwingIMUData_wrapper1, align 8
@"\01knifunptr_PPCommon2_GSGetHardwareSerialNumber" = local_unnamed_addr global ptr @PPCommon_GSGetHardwareSerialNumber_wrapper2, align 8
@"\01knifunptr_PPCommon3_PPGetApplicationDataFromCollectionData" = local_unnamed_addr global ptr @PPCommon_PPGetApplicationDataFromCollectionData_wrapper3, align 8
@"\01knifunptr_PPCommon4_PPGetPlatformVersionsFromCollectionData" = local_unnamed_addr global ptr @PPCommon_PPGetPlatformVersionsFromCollectionData_wrapper4, align 8
@"\01knifunptr_PPCommon5_PPEncodeFloat" = local_unnamed_addr global ptr @PPCommon_PPEncodeFloat_wrapper5, align 8
@"\01knifunptr_PPCommon6_PPDecodeFloat" = local_unnamed_addr global ptr @PPCommon_PPDecodeFloat_wrapper6, align 8
@"\01knifunptr_PPCommon7_PPEncodeFloatArray" = local_unnamed_addr global ptr @PPCommon_PPEncodeFloatArray_wrapper7, align 8
@"\01knifunptr_PPCommon8_PPDecodeFloatArray" = local_unnamed_addr global ptr @PPCommon_PPDecodeFloatArray_wrapper8, align 8
@"\01knifunptr_PPCommon9_PPSerializeTimeSeries" = local_unnamed_addr global ptr @PPCommon_PPSerializeTimeSeries_wrapper9, align 8
@"\01knifunptr_PPCommon10_PPDeserializeTimeSeries" = local_unnamed_addr global ptr @PPCommon_PPDeserializeTimeSeries_wrapper10, align 8
@"\01knifunptr_PPCommon11_PPCreateCompressedSTFIFOParser" = local_unnamed_addr global ptr @PPCommon_PPCreateCompressedSTFIFOParser_wrapper11, align 8
@"\01knifunptr_PPCommon12_PPParseCompressedSTFIFOData" = local_unnamed_addr global ptr @PPCommon_PPParseCompressedSTFIFOData_wrapper12, align 8
@"\01knifunptr_PPCommon13_PPSerializeCalibrations" = local_unnamed_addr global ptr @PPCommon_PPSerializeCalibrations_wrapper13, align 8
@"\01knifunptr_PPCommon14_PPDeserializeCalibrations" = local_unnamed_addr global ptr @PPCommon_PPDeserializeCalibrations_wrapper14, align 8
@"\01knifunptr_PPCommon15_PPParseStationaryDataHeader" = local_unnamed_addr global ptr @PPCommon_PPParseStationaryDataHeader_wrapper15, align 8
@"\01knifunptr_PPCommon16_PPParseStationaryDataSets" = local_unnamed_addr global ptr @PPCommon_PPParseStationaryDataSets_wrapper16, align 8
@"\01knifunptr_PPCommon17_PPParsedStationaryDataSets_free" = local_unnamed_addr global ptr @PPCommon_PPParsedStationaryDataSets_free_wrapper17, align 8
@"\01knifunptr_PPCommon18_PPFingerprintFromRawSensorData" = local_unnamed_addr global ptr @PPCommon_PPFingerprintFromRawSensorData_wrapper18, align 8
@"\01knifunptr_PPCommon19_PPErr_description" = local_unnamed_addr global ptr @PPCommon_PPErr_description_wrapper19, align 8
@"\01knifunptr_PPCommon20_makeHardwareVersion" = local_unnamed_addr global ptr @PPCommon_makeHardwareVersion_wrapper20, align 8
@"\01knifunptr_PPCommon21_PPSensor_type" = local_unnamed_addr global ptr @PPCommon_PPSensor_type_wrapper21, align 8
@"\01knifunptr_PPCommon22_getTimeLong" = local_unnamed_addr global ptr @PPCommon_getTimeLong_wrapper22, align 8
@"\01knifunptr_PPCommon23_setTimeLong" = local_unnamed_addr global ptr @PPCommon_setTimeLong_wrapper23, align 8
@"\01knifunptr_PPCommon24_PPStationaryDataSet_free" = local_unnamed_addr global ptr @PPCommon_PPStationaryDataSet_free_wrapper24, align 8
@"\01knifunptr_PPCommon25_PPResult_failure" = local_unnamed_addr global ptr @PPCommon_PPResult_failure_wrapper25, align 8
@"\01knifunptr_PPCommon26_GSVectorCopyD" = local_unnamed_addr global ptr @PPCommon_GSVectorCopyD_wrapper26, align 8
@"\01knifunptr_PPCommon27_GSUpdateAllSensorCalibrationsWithStationaryDataSets" = local_unnamed_addr global ptr @PPCommon_GSUpdateAllSensorCalibrationsWithStationaryDataSets_wrapper27, align 8
@"\01knifunptr_PPCommon28_PPAllSensorConfigurations_init" = local_unnamed_addr global ptr @PPCommon_PPAllSensorConfigurations_init_wrapper28, align 8
@"\01knifunptr_PPCommon29_PPFreeCompressedSTFIFOParser" = local_unnamed_addr global ptr @PPCommon_PPFreeCompressedSTFIFOParser_wrapper29, align 8
@"\01knifunptr_PPCommon30_PPSensorConfiguration_sampleRate" = local_unnamed_addr global ptr @PPCommon_PPSensorConfiguration_sampleRate_wrapper30, align 8
@"\01knifunptr_PPCommon31_PPSensorGetStationaryStatistics" = local_unnamed_addr global ptr @PPCommon_PPSensorGetStationaryStatistics_wrapper31, align 8
@"\01knifunptr_PPCommon32_GSCalibrationSetDefaultScale" = local_unnamed_addr global ptr @PPCommon_GSCalibrationSetDefaultScale_wrapper32, align 8
@"\01knifunptr_PPCommon33_PPCollection_createFromBinaryData" = local_unnamed_addr global ptr @PPCommon_PPCollection_createFromBinaryData_wrapper33, align 8
@"\01knifunptr_PPCommon34_PPCollection_free" = local_unnamed_addr global ptr @PPCommon_PPCollection_free_wrapper34, align 8
@"\01knifunptr_PPCommon35_PPCollection_hardwareSerialNumber" = local_unnamed_addr global ptr @PPCommon_PPCollection_hardwareSerialNumber_wrapper35, align 8
@"\01knifunptr_PPCommon36_PPCollection_applicationDataStore" = local_unnamed_addr global ptr @PPCommon_PPCollection_applicationDataStore_wrapper36, align 8
@"\01knifunptr_PPCommon37_PPCollection_platformVersions" = local_unnamed_addr global ptr @PPCommon_PPCollection_platformVersions_wrapper37, align 8
@"\01knifunptr_PPCommon38_PPCollection_unixTime" = local_unnamed_addr global ptr @PPCommon_PPCollection_unixTime_wrapper38, align 8
@"\01knifunptr_PPCommon39_PPCollection_lifetimeCollectionCount" = local_unnamed_addr global ptr @PPCommon_PPCollection_lifetimeCollectionCount_wrapper39, align 8
@"\01knifunptr_PPCommon40_PPCollection_createAudioTimeline" = local_unnamed_addr global ptr @PPCommon_PPCollection_createAudioTimeline_wrapper40, align 8
@"\01knifunptr_PPCommon41_PPCollection_freeAudioTimeline" = local_unnamed_addr global ptr @PPCommon_PPCollection_freeAudioTimeline_wrapper41, align 8
@"\01knifunptr_PPCommon42_PPCollection_buttonPressSequenceString" = local_unnamed_addr global ptr @PPCommon_PPCollection_buttonPressSequenceString_wrapper42, align 8
@"\01knifunptr_PPCommon43_PPSatelliteEvent_deserializeNext" = local_unnamed_addr global ptr @PPCommon_PPSatelliteEvent_deserializeNext_wrapper43, align 8
@"\01knifunptr_PPCommon44_PPSatelliteEvent_description" = local_unnamed_addr global ptr @PPCommon_PPSatelliteEvent_description_wrapper44, align 8
@"\01knifunptr_PPCommon45_PPRebootReason_description" = local_unnamed_addr global ptr @PPCommon_PPRebootReason_description_wrapper45, align 8
@"\01knifunptr_PPCommon46_PPGenerateUniqueStaticRandomBluetoothAddress" = local_unnamed_addr global ptr @PPCommon_PPGenerateUniqueStaticRandomBluetoothAddress_wrapper46, align 8
@"\01knifunptr_PPCommon47_PPTinyBitMixer" = local_unnamed_addr global ptr @PPCommon_PPTinyBitMixer_wrapper47, align 8
@"\01knifunptr_PPCommon48_PPRingUser_init" = local_unnamed_addr global ptr @PPCommon_PPRingUser_init_wrapper48, align 8
@"\01knifunptr_PPCommon49_PPRingApplicationData_init" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_init_wrapper49, align 8
@"\01knifunptr_PPCommon50_PPRingApplicationData_fingerprintMatchesUserId" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_fingerprintMatchesUserId_wrapper50, align 8
@"\01knifunptr_PPCommon51_PPRingApplicationData_fingerprintMatchesNoUser" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_fingerprintMatchesNoUser_wrapper51, align 8
@"\01knifunptr_PPCommon52_PPRingApplicationData_fingerprintMatchesFailsafe" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_fingerprintMatchesFailsafe_wrapper52, align 8
@"\01knifunptr_PPCommon53_PPRingApplicationData_hasUser" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_hasUser_wrapper53, align 8
@"\01knifunptr_PPCommon54_PPRingApplicationData_serializedSize" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_serializedSize_wrapper54, align 8
@"\01knifunptr_PPCommon55_PPRingApplicationData_serialize" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_serialize_wrapper55, align 8
@"\01knifunptr_PPCommon56_PPRingApplicationData_deserialize" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_deserialize_wrapper56, align 8
@"\01knifunptr_PPCommon57_PPRingApplicationData_deserializeFromCollectionData" = local_unnamed_addr global ptr @PPCommon_PPRingApplicationData_deserializeFromCollectionData_wrapper57, align 8
@"\01knifunptr_PPCommon58_PPCollectionSimple_unixTime" = local_unnamed_addr global ptr @PPCommon_PPCollectionSimple_unixTime_wrapper58, align 8
@"\01knifunptr_PPCommon59_PPCollectionSimple_buttonPressSequenceString" = local_unnamed_addr global ptr @PPCommon_PPCollectionSimple_buttonPressSequenceString_wrapper59, align 8
@"\01knifunptr_PPCommon60_PPCollectionSimple_lifetimeCollectionCount" = local_unnamed_addr global ptr @PPCommon_PPCollectionSimple_lifetimeCollectionCount_wrapper60, align 8
@"\01knifunptr_PPCommon61_PPCollectionSimple_createAudioTimeline" = local_unnamed_addr global ptr @PPCommon_PPCollectionSimple_createAudioTimeline_wrapper61, align 8
@PPErrorDomain = external local_unnamed_addr constant ptr, align 8
@"\01knifunptr_PPCommon62_PPErrorDomain_getter" = local_unnamed_addr global ptr @PPCommon_PPErrorDomain_getter_wrapper62, align 8
@__func__.PPParseCompressedSTFIFOData = private unnamed_addr constant [28 x i8] c"PPParseCompressedSTFIFOData\00", align 1
@.str = private unnamed_addr constant [12 x i8] c"PPParsing.h\00", align 1
@.str.1 = private unnamed_addr constant [2 x i8] c"0\00", align 1
@__func__.PPSerializeCalibrations = private unnamed_addr constant [24 x i8] c"PPSerializeCalibrations\00", align 1
@__func__.PPDeserializeCalibrations = private unnamed_addr constant [26 x i8] c"PPDeserializeCalibrations\00", align 1
@__func__.PPParseStationaryDataSets = private unnamed_addr constant [26 x i8] c"PPParseStationaryDataSets\00", align 1
@__func__.PPParsedStationaryDataSets_free = private unnamed_addr constant [32 x i8] c"PPParsedStationaryDataSets_free\00", align 1
@__func__.PPSensor_type = private unnamed_addr constant [14 x i8] c"PPSensor_type\00", align 1
@.str.2 = private unnamed_addr constant [10 x i8] c"PPTypes.h\00", align 1
@__func__.setTimeLong = private unnamed_addr constant [12 x i8] c"setTimeLong\00", align 1
@.str.3 = private unnamed_addr constant [21 x i8] c"timestamp >> 24 == 0\00", align 1
@__func__.PPFreeCompressedSTFIFOParser = private unnamed_addr constant [29 x i8] c"PPFreeCompressedSTFIFOParser\00", align 1
@__func__.PPSensorGetStationaryStatistics = private unnamed_addr constant [32 x i8] c"PPSensorGetStationaryStatistics\00", align 1
@__func__.GSCalibrationSetDefaultScale = private unnamed_addr constant [29 x i8] c"GSCalibrationSetDefaultScale\00", align 1

; Function Attrs: uwtable(sync)
define void @PPCollectionSimple_unixTime(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) local_unnamed_addr #0 {
  %3 = alloca %struct.PPResult_t, align 8
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false)
  call void @llvm.lifetime.start.p0(i64 1384, ptr nonnull %3) #13
  call void @PPCollection_unixTime(ptr dead_on_unwind nonnull writable sret(%struct.PPResult_t) align 8 %3, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  %4 = load i32, ptr %3, align 8, !tbaa !12
  %5 = icmp eq i32 %4, 0
  br i1 %5, label %6, label %10

6:                                                ; preds = %2
  %7 = getelementptr inbounds i8, ptr %3, i64 8
  %8 = load i32, ptr %7, align 8, !tbaa !17
  %9 = getelementptr inbounds i8, ptr %0, i64 4
  store i32 %8, ptr %9, align 4, !tbaa !18
  br label %10

10:                                               ; preds = %2, %6
  store i32 %4, ptr %0, align 8
  call void @llvm.lifetime.end.p0(i64 1384, ptr nonnull %3) #13
  ret void
}

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: write)
declare void @llvm.memset.p0.i64(ptr nocapture writeonly, i8, i64, i1 immarg) #1

; Function Attrs: nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.start.p0(i64 immarg, ptr nocapture) #2

declare void @PPCollection_unixTime(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8, ptr noundef) local_unnamed_addr #3

; Function Attrs: nocallback nofree nosync nounwind willreturn memory(argmem: readwrite)
declare void @llvm.lifetime.end.p0(i64 immarg, ptr nocapture) #2

; Function Attrs: uwtable(sync)
define void @PPCollectionSimple_buttonPressSequenceString(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) local_unnamed_addr #0 {
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false)
  %3 = tail call ptr @PPCollection_buttonPressSequenceString(ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  %4 = icmp eq ptr %3, null
  br i1 %4, label %7, label %5

5:                                                ; preds = %2
  %6 = getelementptr inbounds i8, ptr %0, i64 8
  store ptr %3, ptr %6, align 8, !tbaa !24
  br label %7

7:                                                ; preds = %2, %5
  %8 = phi i32 [ 0, %5 ], [ 19, %2 ]
  store i32 %8, ptr %0, align 8
  ret void
}

declare ptr @PPCollection_buttonPressSequenceString(ptr noundef) local_unnamed_addr #3

; Function Attrs: uwtable(sync)
define void @PPCollectionSimple_lifetimeCollectionCount(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) local_unnamed_addr #0 {
  %3 = alloca %struct.PPResult_t, align 8
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false)
  call void @llvm.lifetime.start.p0(i64 1384, ptr nonnull %3) #13
  call void @PPCollection_lifetimeCollectionCount(ptr dead_on_unwind nonnull writable sret(%struct.PPResult_t) align 8 %3, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  %4 = load i32, ptr %3, align 8, !tbaa !12
  %5 = icmp eq i32 %4, 0
  br i1 %5, label %6, label %10

6:                                                ; preds = %2
  %7 = getelementptr inbounds i8, ptr %3, i64 8
  %8 = load i32, ptr %7, align 8, !tbaa !17
  %9 = getelementptr inbounds i8, ptr %0, i64 48
  store i32 %8, ptr %9, align 8, !tbaa !25
  br label %10

10:                                               ; preds = %2, %6
  store i32 %4, ptr %0, align 8
  call void @llvm.lifetime.end.p0(i64 1384, ptr nonnull %3) #13
  ret void
}

declare void @PPCollection_lifetimeCollectionCount(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8, ptr noundef) local_unnamed_addr #3

; Function Attrs: uwtable(sync)
define void @PPCollectionSimple_createAudioTimeline(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) local_unnamed_addr #0 {
  %3 = alloca %struct.PPResult_t, align 8
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false)
  call void @llvm.lifetime.start.p0(i64 1384, ptr nonnull %3) #13
  call void @PPCollection_createAudioTimeline(ptr dead_on_unwind nonnull writable sret(%struct.PPResult_t) align 8 %3, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  %4 = load i32, ptr %3, align 8, !tbaa !12
  %5 = icmp eq i32 %4, 0
  br i1 %5, label %6, label %9

6:                                                ; preds = %2
  %7 = getelementptr inbounds i8, ptr %0, i64 16
  %8 = getelementptr inbounds i8, ptr %3, i64 8
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 8 dereferenceable(32) %7, ptr noundef nonnull align 8 dereferenceable(32) %8, i64 32, i1 false), !tbaa.struct !26
  br label %9

9:                                                ; preds = %2, %6
  store i32 %4, ptr %0, align 8
  call void @llvm.lifetime.end.p0(i64 1384, ptr nonnull %3) #13
  ret void
}

declare void @PPCollection_createAudioTimeline(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8, ptr noundef) local_unnamed_addr #3

; Function Attrs: nocallback nofree nounwind willreturn memory(argmem: readwrite)
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly, ptr noalias nocapture readonly, i64, i1 immarg) #4

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_GSParseRecordsInRawData_wrapper0(ptr noundef %0, ptr noundef %1, i64 noundef %2) #5 {
  %4 = tail call i32 @GSParseRecordsInRawData(ptr noundef %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %4
}

declare i32 @GSParseRecordsInRawData(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define [2 x i64] @PPCommon_GSGetSwingTimestampInSecondsFromSwingIMUData_wrapper1(ptr noundef %0, i32 noundef %1) #5 {
  %3 = tail call [2 x i64] @GSGetSwingTimestampInSecondsFromSwingIMUData(ptr noundef %0, i32 noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret [2 x i64] %3
}

declare [2 x i64] @GSGetSwingTimestampInSecondsFromSwingIMUData(ptr noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_GSGetHardwareSerialNumber_wrapper2(ptr dead_on_unwind noalias writable sret(%struct.PPParsedSerialNumber_t_) align 4 %0, ptr noundef %1, i32 noundef %2) #5 {
  tail call void @GSGetHardwareSerialNumber(ptr dead_on_unwind writable sret(%struct.PPParsedSerialNumber_t_) align 4 %0, ptr noundef %1, i32 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @GSGetHardwareSerialNumber(ptr dead_on_unwind writable sret(%struct.PPParsedSerialNumber_t_) align 4, ptr noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPGetApplicationDataFromCollectionData_wrapper3(ptr dead_on_unwind noalias writable sret(%struct.PPParsedApplicationData_t) align 8 %0, ptr noundef %1, i32 noundef %2) #5 {
  tail call void @PPGetApplicationDataFromCollectionData(ptr dead_on_unwind writable sret(%struct.PPParsedApplicationData_t) align 8 %0, ptr noundef %1, i32 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPGetApplicationDataFromCollectionData(ptr dead_on_unwind writable sret(%struct.PPParsedApplicationData_t) align 8, ptr noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i64 @PPCommon_PPGetPlatformVersionsFromCollectionData_wrapper4(ptr noundef %0, i32 noundef %1) #5 {
  %3 = tail call i64 @PPGetPlatformVersionsFromCollectionData(ptr noundef %0, i32 noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret i64 %3
}

declare i64 @PPGetPlatformVersionsFromCollectionData(ptr noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPEncodeFloat_wrapper5(float noundef %0) #5 {
  %2 = tail call i32 @PPEncodeFloat(float noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %2
}

declare i32 @PPEncodeFloat(float noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define float @PPCommon_PPDecodeFloat_wrapper6(i32 noundef %0) #5 {
  %2 = tail call float @PPDecodeFloat(i32 noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret float %2
}

declare float @PPDecodeFloat(i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPEncodeFloatArray_wrapper7(ptr noundef %0, ptr noundef %1, i64 noundef %2) #5 {
  tail call void @PPEncodeFloatArray(ptr noundef %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPEncodeFloatArray(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPDecodeFloatArray_wrapper8(ptr noundef %0, ptr noundef %1, i64 noundef %2) #5 {
  tail call void @PPDecodeFloatArray(ptr noundef %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPDecodeFloatArray(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPSerializeTimeSeries_wrapper9(ptr noundef %0, ptr noundef %1, [2 x i64] %2) #5 {
  %4 = tail call i32 @PPSerializeTimeSeries(ptr noundef %0, ptr noundef %1, [2 x i64] %2), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %4
}

declare i32 @PPSerializeTimeSeries(ptr noundef, ptr noundef, [2 x i64]) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPDeserializeTimeSeries_wrapper10(ptr noundef %0, ptr noundef %1, i64 noundef %2) #5 {
  %4 = tail call i32 @PPDeserializeTimeSeries(ptr noundef %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %4
}

declare i32 @PPDeserializeTimeSeries(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(none) uwtable(sync)
define noalias noundef ptr @PPCommon_PPCreateCompressedSTFIFOParser_wrapper11(ptr nocapture readonly %0, ptr nocapture readonly %1, i8 zeroext %2) #6 {
  ret ptr null
}

; Function Attrs: alwaysinline noreturn uwtable(sync)
define noundef i32 @PPCommon_PPParseCompressedSTFIFOData_wrapper12(ptr nocapture readnone %0, ptr nocapture readnone %1, i32 %2, ptr nocapture readnone %3, ptr nocapture readnone %4) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPParseCompressedSTFIFOData, ptr noundef nonnull @.str, i32 noundef 351, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline noreturn uwtable(sync)
define noundef i32 @PPCommon_PPSerializeCalibrations_wrapper13(ptr nocapture readnone %0, ptr nocapture readnone %1, ptr nocapture readonly %2) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPSerializeCalibrations, ptr noundef nonnull @.str, i32 noundef 357, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline noreturn uwtable(sync)
define noundef i32 @PPCommon_PPDeserializeCalibrations_wrapper14(ptr nocapture readnone %0, ptr nocapture readnone %1, i64 %2) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPDeserializeCalibrations, ptr noundef nonnull @.str, i32 noundef 363, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPParseStationaryDataHeader_wrapper15(ptr dead_on_unwind noalias writable sret(%struct.PPParsedStationaryDataHeader_t) align 4 %0, ptr noundef %1, i64 noundef %2) #5 {
  tail call void @PPParseStationaryDataHeader(ptr dead_on_unwind writable sret(%struct.PPParsedStationaryDataHeader_t) align 4 %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPParseStationaryDataHeader(ptr dead_on_unwind writable sret(%struct.PPParsedStationaryDataHeader_t) align 4, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline noreturn uwtable(sync)
define void @PPCommon_PPParseStationaryDataSets_wrapper16(ptr dead_on_unwind noalias nocapture readnone sret(%struct.PPParsedStationaryDataSets_t) align 8 %0, ptr nocapture readnone %1, i64 %2, i32 %3, ptr nocapture readonly %4) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPParseStationaryDataSets, ptr noundef nonnull @.str, i32 noundef 399, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline noreturn uwtable(sync)
define void @PPCommon_PPParsedStationaryDataSets_free_wrapper17(ptr nocapture readonly %0) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPParsedStationaryDataSets_free, ptr noundef nonnull @.str, i32 noundef 403, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPFingerprintFromRawSensorData_wrapper18(ptr dead_on_unwind noalias writable sret(%struct.PPRawSensorDataFingerprint_t) align 8 %0, ptr noundef %1, i32 noundef %2) #5 {
  tail call void @PPFingerprintFromRawSensorData(ptr dead_on_unwind writable sret(%struct.PPRawSensorDataFingerprint_t) align 8 %0, ptr noundef %1, i32 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPFingerprintFromRawSensorData(ptr dead_on_unwind writable sret(%struct.PPRawSensorDataFingerprint_t) align 8, ptr noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define ptr @PPCommon_PPErr_description_wrapper19(i32 noundef %0) #5 {
  %2 = tail call ptr @PPErr_description(i32 noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret ptr %2
}

declare ptr @PPErr_description(i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i64 @PPCommon_makeHardwareVersion_wrapper20(i32 noundef %0, i32 noundef %1) #5 {
  %3 = tail call i64 @makeHardwareVersion(i32 noundef %0, i32 noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret i64 %3
}

declare i64 @makeHardwareVersion(i32 noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define range(i32 1, 256) i32 @PPCommon_PPSensor_type_wrapper21(i32 noundef %0) #5 {
  switch i32 %0, label %6 [
    i32 0, label %7
    i32 3, label %7
    i32 1, label %2
    i32 4, label %2
    i32 2, label %3
    i32 5, label %4
    i32 6, label %4
    i32 254, label %5
    i32 255, label %5
  ]

2:                                                ; preds = %1, %1
  br label %7

3:                                                ; preds = %1
  br label %7

4:                                                ; preds = %1, %1
  br label %7

5:                                                ; preds = %1, %1
  br label %7

6:                                                ; preds = %1
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPSensor_type, ptr noundef nonnull @.str.2, i32 noundef 240, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable

7:                                                ; preds = %1, %1, %2, %3, %4, %5
  %8 = phi i32 [ 255, %5 ], [ 2, %4 ], [ 4, %3 ], [ 3, %2 ], [ 1, %1 ], [ 1, %1 ]
  ret i32 %8
}

; Function Attrs: alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: read) uwtable(sync)
define range(i32 0, 16777216) i32 @PPCommon_getTimeLong_wrapper22(ptr nocapture noundef readonly %0) #8 {
  %2 = load i8, ptr %0, align 1, !tbaa !17
  %3 = zext i8 %2 to i32
  %4 = getelementptr inbounds i8, ptr %0, i64 1
  %5 = load i8, ptr %4, align 1, !tbaa !17
  %6 = zext i8 %5 to i32
  %7 = shl nuw nsw i32 %3, 16
  %8 = shl nuw nsw i32 %6, 8
  %9 = or disjoint i32 %8, %7
  %10 = getelementptr inbounds i8, ptr %0, i64 2
  %11 = load i8, ptr %10, align 1, !tbaa !17
  %12 = zext i8 %11 to i32
  %13 = or disjoint i32 %9, %12
  ret i32 %13
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_setTimeLong_wrapper23(ptr nocapture noundef writeonly %0, i32 noundef %1) #5 {
  %3 = icmp ugt i32 %1, 16777215
  br i1 %3, label %4, label %5, !prof !31

4:                                                ; preds = %2
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.setTimeLong, ptr noundef nonnull @.str.2, i32 noundef 484, ptr noundef nonnull @.str.3) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable

5:                                                ; preds = %2
  %6 = lshr i32 %1, 16
  %7 = trunc nuw i32 %6 to i8
  store i8 %7, ptr %0, align 1, !tbaa !17
  %8 = lshr i32 %1, 8
  %9 = trunc i32 %8 to i8
  %10 = getelementptr inbounds i8, ptr %0, i64 1
  store i8 %9, ptr %10, align 1, !tbaa !17
  %11 = trunc i32 %1 to i8
  %12 = getelementptr inbounds i8, ptr %0, i64 2
  store i8 %11, ptr %12, align 1, !tbaa !17
  ret void
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPStationaryDataSet_free_wrapper24(ptr nocapture noundef readonly %0) #5 {
  %2 = alloca %struct.PPStationaryDataSet_t, align 8
  call void @llvm.lifetime.start.p0(i64 24, ptr nonnull %2) #13
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 8 dereferenceable(24) %2, ptr noundef nonnull align 8 dereferenceable(24) %0, i64 24, i1 false), !tbaa.struct !32
  call void @PPStationaryDataSet_free(ptr noundef nonnull %2), !clang.arc.no_objc_arc_exceptions !11
  call void @llvm.lifetime.end.p0(i64 24, ptr nonnull %2) #13
  ret void
}

declare void @PPStationaryDataSet_free(ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: write) uwtable(sync)
define void @PPCommon_PPResult_failure_wrapper25(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.PPResult_t) align 8 %0, i32 noundef %1) #9 {
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(1384) %0, i8 0, i64 1384, i1 false), !alias.scope !33
  store i32 %1, ptr %0, align 8, !tbaa !12, !alias.scope !33
  ret void
}

; Function Attrs: alwaysinline nofree norecurse nosync nounwind memory(argmem: readwrite) uwtable(sync)
define void @PPCommon_GSVectorCopyD_wrapper26(ptr nocapture noundef writeonly %0, ptr nocapture noundef readonly %1, i32 noundef %2) #10 {
  %4 = icmp sgt i32 %2, 0
  br i1 %4, label %5, label %36

5:                                                ; preds = %3
  %6 = ptrtoint ptr %0 to i64
  %7 = ptrtoint ptr %1 to i64
  %8 = zext nneg i32 %2 to i64
  %9 = icmp ult i32 %2, 4
  %10 = sub i64 %6, %7
  %11 = icmp ult i64 %10, 32
  %12 = or i1 %9, %11
  br i1 %12, label %27, label %13

13:                                               ; preds = %5
  %14 = and i64 %8, 2147483644
  br label %15

15:                                               ; preds = %15, %13
  %16 = phi i64 [ 0, %13 ], [ %23, %15 ]
  %17 = getelementptr inbounds double, ptr %1, i64 %16
  %18 = getelementptr inbounds i8, ptr %17, i64 16
  %19 = load <2 x double>, ptr %17, align 8, !tbaa !36
  %20 = load <2 x double>, ptr %18, align 8, !tbaa !36
  %21 = getelementptr inbounds double, ptr %0, i64 %16
  %22 = getelementptr inbounds i8, ptr %21, i64 16
  store <2 x double> %19, ptr %21, align 8, !tbaa !36
  store <2 x double> %20, ptr %22, align 8, !tbaa !36
  %23 = add nuw i64 %16, 4
  %24 = icmp eq i64 %23, %14
  br i1 %24, label %25, label %15, !llvm.loop !38

25:                                               ; preds = %15
  %26 = icmp eq i64 %14, %8
  br i1 %26, label %36, label %27

27:                                               ; preds = %25, %5
  %28 = phi i64 [ 0, %5 ], [ %14, %25 ]
  br label %29

29:                                               ; preds = %27, %29
  %30 = phi i64 [ %34, %29 ], [ %28, %27 ]
  %31 = getelementptr inbounds double, ptr %1, i64 %30
  %32 = load double, ptr %31, align 8, !tbaa !36
  %33 = getelementptr inbounds double, ptr %0, i64 %30
  store double %32, ptr %33, align 8, !tbaa !36
  %34 = add nuw nsw i64 %30, 1
  %35 = icmp eq i64 %34, %8
  br i1 %35, label %36, label %29, !llvm.loop !42

36:                                               ; preds = %29, %25, %3
  ret void
}

; Function Attrs: alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(none) uwtable(sync)
define noundef i32 @PPCommon_GSUpdateAllSensorCalibrationsWithStationaryDataSets_wrapper27(ptr nocapture readnone %0, ptr nocapture readnone %1, i32 %2, i64 %3, ptr nocapture readonly %4, i32 %5) #6 {
  ret i32 1
}

; Function Attrs: alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(none) uwtable(sync)
define noundef i32 @PPCommon_PPAllSensorConfigurations_init_wrapper28(ptr nocapture readnone %0, i64 %1, ptr nocapture readnone %2, i64 %3) #6 {
  ret i32 1
}

; Function Attrs: alwaysinline noreturn uwtable(sync)
define void @PPCommon_PPFreeCompressedSTFIFOParser_wrapper29(ptr nocapture readnone %0) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPFreeCompressedSTFIFOParser, ptr noundef nonnull @.str.2, i32 noundef 593, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(none) uwtable(sync)
define noundef i32 @PPCommon_PPSensorConfiguration_sampleRate_wrapper30(ptr nocapture readnone %0, ptr nocapture readnone %1) #6 {
  ret i32 1
}

; Function Attrs: alwaysinline noreturn uwtable(sync)
define noundef zeroext i8 @PPCommon_PPSensorGetStationaryStatistics_wrapper31(ptr nocapture readnone %0, i32 %1, i32 %2, [2 x i64] %3) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.PPSensorGetStationaryStatistics, ptr noundef nonnull @.str.2, i32 noundef 606, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline noreturn uwtable(sync)
define void @PPCommon_GSCalibrationSetDefaultScale_wrapper32(ptr nocapture readnone %0, ptr nocapture readnone %1) #7 {
  tail call void @__assert_rtn(ptr noundef nonnull @__func__.GSCalibrationSetDefaultScale, ptr noundef nonnull @.str.2, i32 noundef 610, ptr noundef nonnull @.str.1) #14, !clang.arc.no_objc_arc_exceptions !11
  unreachable
}

; Function Attrs: alwaysinline uwtable(sync)
define ptr @PPCommon_PPCollection_createFromBinaryData_wrapper33(ptr noundef %0, i64 noundef %1, ptr noundef %2) #5 {
  %4 = tail call ptr @PPCollection_createFromBinaryData(ptr noundef %0, i64 noundef %1, ptr noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret ptr %4
}

declare ptr @PPCollection_createFromBinaryData(ptr noundef, i64 noundef, ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_free_wrapper34(ptr noundef %0) #5 {
  tail call void @PPCollection_free(ptr noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPCollection_free(ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_hardwareSerialNumber_wrapper35(ptr dead_on_unwind noalias writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1) #5 {
  tail call void @PPCollection_hardwareSerialNumber(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPCollection_hardwareSerialNumber(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8, ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_applicationDataStore_wrapper36(ptr dead_on_unwind noalias writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1) #5 {
  tail call void @PPCollection_applicationDataStore(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPCollection_applicationDataStore(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8, ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_platformVersions_wrapper37(ptr dead_on_unwind noalias writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1) #5 {
  tail call void @PPCollection_platformVersions(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPCollection_platformVersions(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8, ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_unixTime_wrapper38(ptr dead_on_unwind noalias writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1) #5 {
  tail call void @PPCollection_unixTime(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_lifetimeCollectionCount_wrapper39(ptr dead_on_unwind noalias writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1) #5 {
  tail call void @PPCollection_lifetimeCollectionCount(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_createAudioTimeline_wrapper40(ptr dead_on_unwind noalias writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1) #5 {
  tail call void @PPCollection_createAudioTimeline(ptr dead_on_unwind writable sret(%struct.PPResult_t) align 8 %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollection_freeAudioTimeline_wrapper41(ptr nocapture noundef readonly %0) #5 {
  %2 = alloca %struct.PPResultAudioTimeline_t, align 8
  call void @llvm.lifetime.start.p0(i64 32, ptr nonnull %2) #13
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 8 dereferenceable(32) %2, ptr noundef nonnull align 8 dereferenceable(32) %0, i64 32, i1 false), !tbaa.struct !26
  call void @PPCollection_freeAudioTimeline(ptr noundef nonnull %2), !clang.arc.no_objc_arc_exceptions !11
  call void @llvm.lifetime.end.p0(i64 32, ptr nonnull %2) #13
  ret void
}

declare void @PPCollection_freeAudioTimeline(ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define ptr @PPCommon_PPCollection_buttonPressSequenceString_wrapper42(ptr noundef %0) #5 {
  %2 = tail call ptr @PPCollection_buttonPressSequenceString(ptr noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret ptr %2
}

; Function Attrs: alwaysinline uwtable(sync)
define [2 x i64] @PPCommon_PPSatelliteEvent_deserializeNext_wrapper43(ptr noundef %0, ptr noundef %1) #5 {
  %3 = tail call [2 x i64] @PPSatelliteEvent_deserializeNext(ptr noundef %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret [2 x i64] %3
}

declare [2 x i64] @PPSatelliteEvent_deserializeNext(ptr noundef, ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPSatelliteEvent_description_wrapper44([2 x i64] %0, ptr noundef %1, i64 noundef %2) #5 {
  %4 = tail call i32 @PPSatelliteEvent_description([2 x i64] %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %4
}

declare i32 @PPSatelliteEvent_description([2 x i64], ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define ptr @PPCommon_PPRebootReason_description_wrapper45(i32 noundef %0, i32 noundef %1) #5 {
  %3 = tail call ptr @PPRebootReason_description(i32 noundef %0, i32 noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret ptr %3
}

declare ptr @PPRebootReason_description(i32 noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i48 @PPCommon_PPGenerateUniqueStaticRandomBluetoothAddress_wrapper46(i64 %0) #5 {
  %2 = and i64 %0, 281474976710655
  %3 = tail call i48 @PPGenerateUniqueStaticRandomBluetoothAddress(i64 %2), !clang.arc.no_objc_arc_exceptions !11
  ret i48 %3
}

declare i48 @PPGenerateUniqueStaticRandomBluetoothAddress(i64) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPTinyBitMixer_wrapper47(i32 noundef %0) #5 {
  %2 = tail call i32 @PPTinyBitMixer(i32 noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %2
}

declare i32 @PPTinyBitMixer(i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPRingUser_init_wrapper48(ptr dead_on_unwind noalias writable sret(%struct.PPRingUser_t) align 1 %0, ptr noundef %1) #5 {
  tail call void @PPRingUser_init(ptr dead_on_unwind writable sret(%struct.PPRingUser_t) align 1 %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret void
}

declare void @PPRingUser_init(ptr dead_on_unwind writable sret(%struct.PPRingUser_t) align 1, ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPRingApplicationData_init_wrapper49(ptr dead_on_unwind noalias writable sret(%struct.PPRingApplicationData_t) align 4 %0, ptr nocapture noundef readonly %1, i32 noundef %2) #5 {
  %4 = alloca %struct.PPRingUser_t, align 1
  call void @llvm.lifetime.start.p0(i64 129, ptr nonnull %4) #13
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 1 dereferenceable(129) %4, ptr noundef nonnull align 1 dereferenceable(129) %1, i64 129, i1 false), !tbaa.struct !43
  call void @PPRingApplicationData_init(ptr dead_on_unwind writable sret(%struct.PPRingApplicationData_t) align 4 %0, ptr noundef nonnull %4, i32 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  call void @llvm.lifetime.end.p0(i64 129, ptr nonnull %4) #13
  ret void
}

declare void @PPRingApplicationData_init(ptr dead_on_unwind writable sret(%struct.PPRingApplicationData_t) align 4, ptr noundef, i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define zeroext i1 @PPCommon_PPRingApplicationData_fingerprintMatchesUserId_wrapper50(i32 noundef %0, ptr noundef %1) #5 {
  %3 = tail call zeroext i1 @PPRingApplicationData_fingerprintMatchesUserId(i32 noundef %0, ptr noundef %1), !clang.arc.no_objc_arc_exceptions !11
  ret i1 %3
}

declare zeroext i1 @PPRingApplicationData_fingerprintMatchesUserId(i32 noundef, ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define zeroext i1 @PPCommon_PPRingApplicationData_fingerprintMatchesNoUser_wrapper51(i32 noundef %0) #5 {
  %2 = tail call zeroext i1 @PPRingApplicationData_fingerprintMatchesNoUser(i32 noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret i1 %2
}

declare zeroext i1 @PPRingApplicationData_fingerprintMatchesNoUser(i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define zeroext i1 @PPCommon_PPRingApplicationData_fingerprintMatchesFailsafe_wrapper52(i32 noundef %0) #5 {
  %2 = tail call zeroext i1 @PPRingApplicationData_fingerprintMatchesFailsafe(i32 noundef %0), !clang.arc.no_objc_arc_exceptions !11
  ret i1 %2
}

declare zeroext i1 @PPRingApplicationData_fingerprintMatchesFailsafe(i32 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define zeroext i1 @PPCommon_PPRingApplicationData_hasUser_wrapper53(ptr nocapture noundef readonly %0) #5 {
  %2 = alloca %struct.PPRingApplicationData_t, align 4
  call void @llvm.lifetime.start.p0(i64 140, ptr nonnull %2) #13
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 4 dereferenceable(140) %2, ptr noundef nonnull align 4 dereferenceable(140) %0, i64 140, i1 false), !tbaa.struct !44
  %3 = call zeroext i1 @PPRingApplicationData_hasUser(ptr noundef nonnull %2), !clang.arc.no_objc_arc_exceptions !11
  call void @llvm.lifetime.end.p0(i64 140, ptr nonnull %2) #13
  ret i1 %3
}

declare zeroext i1 @PPRingApplicationData_hasUser(ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i64 @PPCommon_PPRingApplicationData_serializedSize_wrapper54(ptr nocapture noundef readonly %0) #5 {
  %2 = alloca %struct.PPRingApplicationData_t, align 4
  call void @llvm.lifetime.start.p0(i64 140, ptr nonnull %2) #13
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 4 dereferenceable(140) %2, ptr noundef nonnull align 4 dereferenceable(140) %0, i64 140, i1 false), !tbaa.struct !44
  %3 = call i64 @PPRingApplicationData_serializedSize(ptr noundef nonnull %2), !clang.arc.no_objc_arc_exceptions !11
  call void @llvm.lifetime.end.p0(i64 140, ptr nonnull %2) #13
  ret i64 %3
}

declare i64 @PPRingApplicationData_serializedSize(ptr noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPRingApplicationData_serialize_wrapper55(ptr nocapture noundef readonly %0, ptr noundef %1, i64 noundef %2) #5 {
  %4 = alloca %struct.PPRingApplicationData_t, align 4
  call void @llvm.lifetime.start.p0(i64 140, ptr nonnull %4) #13
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 4 dereferenceable(140) %4, ptr noundef nonnull align 4 dereferenceable(140) %0, i64 140, i1 false), !tbaa.struct !44
  %5 = call i32 @PPRingApplicationData_serialize(ptr noundef nonnull %4, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  call void @llvm.lifetime.end.p0(i64 140, ptr nonnull %4) #13
  ret i32 %5
}

declare i32 @PPRingApplicationData_serialize(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPRingApplicationData_deserialize_wrapper56(ptr noundef %0, ptr noundef %1, i64 noundef %2) #5 {
  %4 = tail call i32 @PPRingApplicationData_deserialize(ptr noundef %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %4
}

declare i32 @PPRingApplicationData_deserialize(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define i32 @PPCommon_PPRingApplicationData_deserializeFromCollectionData_wrapper57(ptr noundef %0, ptr noundef %1, i64 noundef %2) #5 {
  %4 = tail call i32 @PPRingApplicationData_deserializeFromCollectionData(ptr noundef %0, ptr noundef %1, i64 noundef %2), !clang.arc.no_objc_arc_exceptions !11
  ret i32 %4
}

declare i32 @PPRingApplicationData_deserializeFromCollectionData(ptr noundef, ptr noundef, i64 noundef) local_unnamed_addr #3

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollectionSimple_unixTime_wrapper58(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) #5 {
  %3 = alloca %struct.PPResult_t, align 8
  tail call void @llvm.experimental.noalias.scope.decl(metadata !45)
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false), !alias.scope !45
  call void @llvm.lifetime.start.p0(i64 1384, ptr nonnull %3) #13, !noalias !45
  call void @PPCollection_unixTime(ptr dead_on_unwind nonnull writable sret(%struct.PPResult_t) align 8 %3, ptr noundef %1), !noalias !45, !clang.arc.no_objc_arc_exceptions !11
  %4 = load i32, ptr %3, align 8, !tbaa !12, !noalias !45
  %5 = icmp eq i32 %4, 0
  br i1 %5, label %6, label %10

6:                                                ; preds = %2
  %7 = getelementptr inbounds i8, ptr %3, i64 8
  %8 = load i32, ptr %7, align 8, !tbaa !17, !noalias !45
  %9 = getelementptr inbounds i8, ptr %0, i64 4
  store i32 %8, ptr %9, align 4, !tbaa !18, !alias.scope !45
  br label %10

10:                                               ; preds = %2, %6
  store i32 %4, ptr %0, align 8, !alias.scope !45
  call void @llvm.lifetime.end.p0(i64 1384, ptr nonnull %3) #13, !noalias !45
  ret void
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollectionSimple_buttonPressSequenceString_wrapper59(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) #5 {
  tail call void @llvm.experimental.noalias.scope.decl(metadata !48)
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false), !alias.scope !48
  %3 = tail call ptr @PPCollection_buttonPressSequenceString(ptr noundef %1), !noalias !48, !clang.arc.no_objc_arc_exceptions !11
  %4 = icmp eq ptr %3, null
  br i1 %4, label %7, label %5

5:                                                ; preds = %2
  %6 = getelementptr inbounds i8, ptr %0, i64 8
  store ptr %3, ptr %6, align 8, !tbaa !24, !alias.scope !48
  br label %7

7:                                                ; preds = %2, %5
  %8 = phi i32 [ 0, %5 ], [ 19, %2 ]
  store i32 %8, ptr %0, align 8, !alias.scope !48
  ret void
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollectionSimple_lifetimeCollectionCount_wrapper60(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) #5 {
  %3 = alloca %struct.PPResult_t, align 8
  tail call void @llvm.experimental.noalias.scope.decl(metadata !51)
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false), !alias.scope !51
  call void @llvm.lifetime.start.p0(i64 1384, ptr nonnull %3) #13, !noalias !51
  call void @PPCollection_lifetimeCollectionCount(ptr dead_on_unwind nonnull writable sret(%struct.PPResult_t) align 8 %3, ptr noundef %1), !noalias !51, !clang.arc.no_objc_arc_exceptions !11
  %4 = load i32, ptr %3, align 8, !tbaa !12, !noalias !51
  %5 = icmp eq i32 %4, 0
  br i1 %5, label %6, label %10

6:                                                ; preds = %2
  %7 = getelementptr inbounds i8, ptr %3, i64 8
  %8 = load i32, ptr %7, align 8, !tbaa !17, !noalias !51
  %9 = getelementptr inbounds i8, ptr %0, i64 48
  store i32 %8, ptr %9, align 8, !tbaa !25, !alias.scope !51
  br label %10

10:                                               ; preds = %2, %6
  store i32 %4, ptr %0, align 8, !alias.scope !51
  call void @llvm.lifetime.end.p0(i64 1384, ptr nonnull %3) #13, !noalias !51
  ret void
}

; Function Attrs: alwaysinline uwtable(sync)
define void @PPCommon_PPCollectionSimple_createAudioTimeline_wrapper61(ptr dead_on_unwind noalias nocapture writable writeonly sret(%struct.SimpleResult_t) align 8 %0, ptr noundef %1) #5 {
  %3 = alloca %struct.PPResult_t, align 8
  tail call void @llvm.experimental.noalias.scope.decl(metadata !54)
  tail call void @llvm.memset.p0.i64(ptr noundef nonnull align 8 dereferenceable(56) %0, i8 0, i64 56, i1 false), !alias.scope !54
  call void @llvm.lifetime.start.p0(i64 1384, ptr nonnull %3) #13, !noalias !54
  call void @PPCollection_createAudioTimeline(ptr dead_on_unwind nonnull writable sret(%struct.PPResult_t) align 8 %3, ptr noundef %1), !noalias !54, !clang.arc.no_objc_arc_exceptions !11
  %4 = load i32, ptr %3, align 8, !tbaa !12, !noalias !54
  %5 = icmp eq i32 %4, 0
  br i1 %5, label %6, label %9

6:                                                ; preds = %2
  %7 = getelementptr inbounds i8, ptr %0, i64 16
  %8 = getelementptr inbounds i8, ptr %3, i64 8
  call void @llvm.memcpy.p0.p0.i64(ptr noundef nonnull align 8 dereferenceable(32) %7, ptr noundef nonnull align 8 dereferenceable(32) %8, i64 32, i1 false), !tbaa.struct !26
  br label %9

9:                                                ; preds = %2, %6
  store i32 %4, ptr %0, align 8, !alias.scope !54
  call void @llvm.lifetime.end.p0(i64 1384, ptr nonnull %3) #13, !noalias !54
  ret void
}

; Function Attrs: alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(none) uwtable(sync)
define ptr @PPCommon_PPErrorDomain_getter_wrapper62() #6 {
  %1 = load ptr, ptr @PPErrorDomain, align 8, !tbaa !29
  ret ptr %1
}

; Function Attrs: cold noreturn
declare void @__assert_rtn(ptr noundef, ptr noundef, i32 noundef, ptr noundef) local_unnamed_addr #11

; Function Attrs: nocallback nofree nosync nounwind willreturn memory(inaccessiblemem: readwrite)
declare void @llvm.experimental.noalias.scope.decl(metadata) #12

attributes #0 = { uwtable(sync) "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #1 = { nocallback nofree nounwind willreturn memory(argmem: write) }
attributes #2 = { nocallback nofree nosync nounwind willreturn memory(argmem: readwrite) }
attributes #3 = { "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #4 = { nocallback nofree nounwind willreturn memory(argmem: readwrite) }
attributes #5 = { alwaysinline uwtable(sync) "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #6 = { alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(none) uwtable(sync) "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #7 = { alwaysinline noreturn uwtable(sync) "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #8 = { alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: read) uwtable(sync) "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #9 = { alwaysinline mustprogress nofree norecurse nosync nounwind willreturn memory(argmem: write) uwtable(sync) "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #10 = { alwaysinline nofree norecurse nosync nounwind memory(argmem: readwrite) uwtable(sync) "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #11 = { cold noreturn "disable-tail-calls"="true" "frame-pointer"="non-leaf" "no-trapping-math"="true" "stack-protector-buffer-size"="8" "target-cpu"="apple-a7" "target-features"="+aes,+fp-armv8,+neon,+perfmon,+sha2,+v8a,+zcm,+zcz" }
attributes #12 = { nocallback nofree nosync nounwind willreturn memory(inaccessiblemem: readwrite) }
attributes #13 = { nounwind }
attributes #14 = { cold noreturn }

!llvm.module.flags = !{!0, !1, !2, !3, !4, !5, !6, !7, !8, !9}
!llvm.linker.options = !{}
!llvm.ident = !{!10}

!0 = !{i32 2, !"SDK Version", [2 x i32] [i32 18, i32 1]}
!1 = !{i32 1, !"Objective-C Version", i32 2}
!2 = !{i32 1, !"Objective-C Image Info Version", i32 0}
!3 = !{i32 1, !"Objective-C Image Info Section", !"__DATA,__objc_imageinfo,regular,no_dead_strip"}
!4 = !{i32 1, !"Objective-C Garbage Collection", i8 0}
!5 = !{i32 1, !"Objective-C Class Properties", i32 64}
!6 = !{i32 1, !"wchar_size", i32 4}
!7 = !{i32 8, !"PIC Level", i32 2}
!8 = !{i32 7, !"uwtable", i32 1}
!9 = !{i32 7, !"frame-pointer", i32 1}
!10 = !{!"clang version 19.1.4 (https://github.com/Kotlin/llvm-project fb492d2475910b83cda3a68b4eee9e87d7e221c1)"}
!11 = !{}
!12 = !{!13, !14, i64 0}
!13 = !{!"", !14, i64 0, !15, i64 8}
!14 = !{!"int", !15, i64 0}
!15 = !{!"omnipotent char", !16, i64 0}
!16 = !{!"Simple C/C++ TBAA"}
!17 = !{!15, !15, i64 0}
!18 = !{!19, !14, i64 4}
!19 = !{!"", !14, i64 0, !14, i64 4, !20, i64 8, !21, i64 16, !14, i64 48}
!20 = !{!"any pointer", !15, i64 0}
!21 = !{!"", !14, i64 0, !14, i64 4, !22, i64 8, !20, i64 16, !23, i64 24, !23, i64 25}
!22 = !{!"long", !15, i64 0}
!23 = !{!"_Bool", !15, i64 0}
!24 = !{!19, !20, i64 8}
!25 = !{!19, !14, i64 48}
!26 = !{i64 0, i64 4, !27, i64 4, i64 4, !27, i64 8, i64 8, !28, i64 16, i64 8, !29, i64 24, i64 1, !30, i64 25, i64 1, !30}
!27 = !{!14, !14, i64 0}
!28 = !{!22, !22, i64 0}
!29 = !{!20, !20, i64 0}
!30 = !{!23, !23, i64 0}
!31 = !{!"branch_weights", !"expected", i32 1, i32 2000}
!32 = !{i64 0, i64 4, !27, i64 8, i64 8, !29, i64 16, i64 4, !27}
!33 = !{!34}
!34 = distinct !{!34, !35, !"PPResult_failure: argument 0"}
!35 = distinct !{!35, !"PPResult_failure"}
!36 = !{!37, !37, i64 0}
!37 = !{!"double", !15, i64 0}
!38 = distinct !{!38, !39, !40, !41}
!39 = !{!"llvm.loop.mustprogress"}
!40 = !{!"llvm.loop.isvectorized", i32 1}
!41 = !{!"llvm.loop.unroll.runtime.disable"}
!42 = distinct !{!42, !39, !40}
!43 = !{i64 0, i64 129, !17}
!44 = !{i64 0, i64 4, !27, i64 4, i64 4, !27, i64 8, i64 129, !17}
!45 = !{!46}
!46 = distinct !{!46, !47, !"PPCollectionSimple_unixTime: argument 0"}
!47 = distinct !{!47, !"PPCollectionSimple_unixTime"}
!48 = !{!49}
!49 = distinct !{!49, !50, !"PPCollectionSimple_buttonPressSequenceString: argument 0"}
!50 = distinct !{!50, !"PPCollectionSimple_buttonPressSequenceString"}
!51 = !{!52}
!52 = distinct !{!52, !53, !"PPCollectionSimple_lifetimeCollectionCount: argument 0"}
!53 = distinct !{!53, !"PPCollectionSimple_lifetimeCollectionCount"}
!54 = !{!55}
!55 = distinct !{!55, !56, !"PPCollectionSimple_createAudioTimeline: argument 0"}
!56 = distinct !{!56, !"PPCollectionSimple_createAudioTimeline"}
